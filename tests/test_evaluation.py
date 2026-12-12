"""Tests for the scorer, using a tiny example that can be checked by hand."""

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evaluation"))
sys.path.insert(0, str(ROOT / "scanners"))

import normalize  # noqa: E402
import score  # noqa: E402

SHA = "a" * 40


def item(item_id, category, path, start=5, end=5, place="head"):
    return {"item_id": item_id, "repo_id": "r1", "category": category, "commit_sha": SHA,
            "label": "positive" if category.startswith("P") else "negative",
            "file_path": path, "line_start": start, "line_end": end, "location": place}


def finding(path, start=5, end=None, rule="x", detector="baseline"):
    return normalize.make_finding(detector, "r1", SHA, path, start, end or start, rule)


# Three secrets (a, b, key) and two lookalikes (c, d).
TRUTH = [item("a", "P1", "a"), item("b", "P2", "b", place="history_only"),
         item("key", "P5", "key.pem", 1, 27), item("c", "N1", "c"), item("d", "N2", "d")]


def test_hand_calculated_example():
    findings = [finding("a", rule="one"), finding("a", rule="two"),   # 1 TP, reported twice
                finding("key.pem", 1),                                 # TP: header inside the block
                finding("c"),                                          # FP lookalike
                finding("e", rule="one"), finding("e", rule="two")]    # 1 FP other
    result = score.evaluate(TRUTH, findings)
    m = result["pooled"]
    assert (m["TP"], m["FN"], m["FP_lookalike"], m["TN"], m["FP_other"]) == (2, 1, 1, 1, 1)
    assert m["precision"] == pytest.approx(2 / 4)
    assert m["recall"] == pytest.approx(2 / 3)
    assert m["f1"] == pytest.approx(4 / 7)          # 2*(1/2)*(2/3) / (1/2 + 2/3)
    assert m["lookalike_fpr"] == pytest.approx(1 / 2)
    assert result["recall_per_location"] == {"head": {"detected": 2, "total": 2},
                                             "history_only": {"detected": 0, "total": 1}}
    assert result["fpr_per_category"]["N1"] == {"reported": 1, "total": 1}
    assert result["recall_per_category"]["P2"] == {"detected": 0, "total": 1}
    assert sorted(e["error"] for e in result["errors"]) == ["FN", "FP_lookalike", "FP_other"]
    assert result["per_repository"]["r1"] == m


def test_other_commit_or_file_does_not_match():
    wrong_commit = normalize.make_finding("baseline", "r1", "b" * 40, "a", 5, 5, "x")
    m = score.evaluate(TRUTH, [wrong_commit, finding("a", 6)])["pooled"]
    assert m["TP"] == 0 and m["FP_other"] == 2


def test_overlapping_unmatched_findings_count_once():
    groups = score.merge_unmatched([finding("e", 1, 3), finding("e", 3, 4), finding("e", 9)])
    assert [(g["line_start"], g["line_end"]) for g in groups] == [(1, 4), (9, 9)]


@pytest.mark.parametrize("bad", [
    finding("key.pem", 20, 30),   # crosses the edge of an item
    finding("two", 4, 9),         # covers two items
])
def test_ambiguous_findings_block_the_metrics(bad):
    truth = TRUTH + [item("x", "P1", "two", 5, 5), item("y", "P1", "two", 8, 8)]
    result = score.evaluate(truth, [bad])
    assert result["status"].startswith("INCOMPLETE")
    assert "pooled" not in result and result["ambiguous"] == [bad]
    decided = score.evaluate(truth, [bad], {score.finding_key(bad): ("other", "checked by hand")})
    assert decided["status"] == "complete" and decided["pooled"]["FP_other"] == 1
    assert decided["decisions"][0]["reason"] == "checked by hand"


@pytest.mark.parametrize("target, choice, reason, message", [
    (finding("a"), "b", "r", "not ambiguous"),                # clear match
    (finding("e"), "a", "r", "not ambiguous"),                # matches nothing
    (finding("key.pem", 20, 30), "a", "r", "overlapped item"),
    (finding("key.pem", 20, 30), "key", "  ", "needs a reason"),
])
def test_invalid_decisions_are_rejected(target, choice, reason, message):
    with pytest.raises(ValueError, match=message):
        score.evaluate(TRUTH, [target], {score.finding_key(target): (choice, reason)})


def test_f1_comes_from_the_counts():
    assert score.metrics(3, 1, 1, 0, 1)["f1"] == 6 / 9
    assert score.metrics(0, 0, 0, 0, 0)["f1"] is None


def test_findings_of_another_detector_are_rejected(tmp_path):
    normalize.write_findings(tmp_path / "findings_gitleaks.csv", [finding("a")])
    with pytest.raises(ValueError, match="another detector"):
        score.load_findings(tmp_path, "gitleaks")


def test_zero_denominators():
    nothing = score.evaluate(TRUTH, [])["pooled"]
    assert nothing["precision"] is None and nothing["f1"] == 0 and nothing["recall"] == 0
    assert nothing["lookalike_fpr"] == 0
    only_wrong = score.evaluate(TRUTH, [finding("c")])["pooled"]
    assert only_wrong["precision"] == 0 and only_wrong["f1"] == 0
    assert score.metrics(0, 0, 0, 0, 0)["recall"] is None
    assert score.metrics(0, 0, 0, 0, 0)["lookalike_fpr"] is None
    assert score.percent(None) == "n/a"


def test_unknown_repository_is_an_error():
    stray = normalize.make_finding("baseline", "other", SHA, "a", 5, 5, "x")
    with pytest.raises(ValueError, match="not in the ground truth"):
        score.evaluate(TRUTH, [stray])

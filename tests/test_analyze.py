"""The predefined H1 decision rule."""

import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "evaluation"))

from analyze import decide_h1  # noqa: E402


def counts(tp, fn=0, fp=0):
    return {"TP": tp, "FN": fn, "FP_lookalike": fp, "FP_other": 0}


def results(gitleaks_tp):
    make = lambda tps: {"pooled": counts(sum(tps), 5 * 10 - sum(tps)),
                        "per_repository": {f"test_{i}": counts(t, 10 - t) for i, t in enumerate(tps)}}
    return {"baseline": make([5] * 5), "gitleaks": make(gitleaks_tp)}


@pytest.mark.parametrize("tps, supported", [
    ([6, 6, 6, 6, 5], True),     # higher pooled, wins 4 of 5 (a tie is not a win)
    ([10, 10, 10, 5, 5], False),  # higher pooled, wins only 3
    ([4, 4, 4, 4, 4], False),
])
def test_h1_needs_both_conditions(tps, supported):
    assert decide_h1(results(tps))["h1_supported"] is supported

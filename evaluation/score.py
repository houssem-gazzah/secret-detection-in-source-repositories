"""Compare scanner findings with the ground truth and compute the metrics.

    .\\.venv\\Scripts\\python.exe evaluation/score.py --split dev

Matching rule (methodology section 6): same repository, same commit, same file,
and one line range contains the other. A finding that touches two planted items
or crosses the edge of one is "ambiguous": it is written to a review file and
no metrics are reported until a person decides.
"""

import argparse
import collections
import csv
import json
import pathlib
import sys

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "scanners"))

import normalize  # noqa: E402

DETECTORS = normalize.DETECTORS
OUTPUT_FILES = ["metrics.json", "metrics.md", "errors.csv", "review_ambiguous.csv"]
LABELS = {"dev": "DEVELOPMENT ONLY - not evidence for the research hypothesis",
          "test": "HELD-OUT TEST SET - final evaluation"}


def read_truth(path):
    """Read the ground truth, turning line numbers into integers."""
    with open(path, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["line_start"], row["line_end"] = int(row["line_start"]), int(row["line_end"])
    return rows


def location(record):
    return record["repo_id"], record["commit_sha"], record["file_path"]


def finding_key(finding):
    return tuple(str(finding[name]) for name in normalize.FIELDS)


# ------------------------------------------------------------ matching

def match_findings(truth, findings, decisions=None):
    """Sort findings into matched, unmatched and ambiguous.

    `decisions` maps finding_key(...) to (item_id or "other", reason). A decision
    is accepted only for a finding that is really ambiguous, only for one of the
    items it overlaps (or "other"), and only with a reason.
    """
    decisions = decisions or {}
    items_at = collections.defaultdict(list)
    for item in truth:
        items_at[location(item)].append(item)

    matched = collections.defaultdict(set)   # item_id -> rule identifiers
    unmatched, ambiguous = [], []
    for finding in findings:
        decision = decisions.get(finding_key(finding))
        start, end = finding["line_start"], finding["line_end"]
        overlapping = [i for i in items_at[location(finding)]
                       if start <= i["line_end"] and end >= i["line_start"]]
        clear = len(overlapping) == 1 and (
            (overlapping[0]["line_start"] <= start and end <= overlapping[0]["line_end"])
            or (start <= overlapping[0]["line_start"] and overlapping[0]["line_end"] <= end))
        if decision is not None and (not overlapping or clear):
            raise ValueError("a decision was given for a finding that is not ambiguous")
        if not overlapping:
            unmatched.append(finding)
        elif clear:
            matched[overlapping[0]["item_id"]].add(finding["rule_id"])
        elif decision is None:
            ambiguous.append(finding)
        else:
            choice, reason = decision
            if not reason.strip():
                raise ValueError("every decision needs a reason")
            if choice == "other":
                unmatched.append(finding)
            elif choice in {i["item_id"] for i in overlapping}:
                matched[choice].add(finding["rule_id"])
            else:
                raise ValueError("a decision must name an overlapped item or 'other'")
    return matched, unmatched, ambiguous


def merge_unmatched(findings):
    """Turn unmatched findings into distinct "other" false alarms.

    Findings in the same repository, commit and file whose lines overlap count
    once, whatever their rule. (Limitation: two different false alarms on the
    same line are counted as one.)
    """
    groups = []
    for finding in sorted(findings, key=lambda f: (location(f), f["line_start"])):
        last = groups[-1] if groups else None
        if last and location(last) == location(finding) and finding["line_start"] <= last["line_end"]:
            last["line_end"] = max(last["line_end"], finding["line_end"])
            last["rules"].add(finding["rule_id"])
        else:
            groups.append({**finding, "rules": {finding["rule_id"]}})
    return groups


# ------------------------------------------------------------ metrics

def ratio(top, bottom):
    """top / bottom, or None ("n/a") when the denominator is zero."""
    return top / bottom if bottom else None


def metrics(tp, fn, fp_lookalike, tn, fp_other):
    """All metrics from the five counts.

    F1 = 2TP / (2TP + FP + FN): the same value as 2PR / (P + R), but taken from
    the counts, so it is also defined (0) when a detector reports nothing.
    """
    precision = ratio(tp, tp + fp_lookalike + fp_other)
    recall = ratio(tp, tp + fn)
    f1 = ratio(2 * tp, 2 * tp + fp_lookalike + fp_other + fn)
    return {"TP": tp, "FN": fn, "FP_lookalike": fp_lookalike, "TN": tn, "FP_other": fp_other,
            "precision": precision, "recall": recall, "f1": f1,
            "lookalike_fpr": ratio(fp_lookalike, fp_lookalike + tn)}


def count(items, detected, other_alarms):
    """The five counts for a set of planted items."""
    positives = [i for i in items if i["label"] == "positive"]
    negatives = [i for i in items if i["label"] == "negative"]
    tp = sum(i["item_id"] in detected for i in positives)
    fp = sum(i["item_id"] in detected for i in negatives)
    return metrics(tp, len(positives) - tp, fp, len(negatives) - fp, other_alarms)


def group_items(items, column, label):
    groups = collections.defaultdict(list)
    for item in items:
        if item["label"] == label:
            groups[item[column]].append(item)
    return sorted(groups.items())


def evaluate(truth, findings, decisions=None):
    """Score one detector."""
    unknown = {f["repo_id"] for f in findings} - {i["repo_id"] for i in truth}
    if unknown:
        raise ValueError(f"findings from repositories not in the ground truth: {unknown}")
    matched, unmatched, ambiguous = match_findings(truth, findings, decisions)
    if ambiguous:
        return {"status": "INCOMPLETE: unresolved ambiguous findings, no metrics",
                "ambiguous": ambiguous}

    others = merge_unmatched(unmatched)
    applied = [{**f, "item_id": decisions[finding_key(f)][0], "reason": decisions[finding_key(f)][1]}
               for f in findings if decisions and finding_key(f) in decisions]
    result = {"status": "complete", "ambiguous": [], "decisions": applied,
              "raw_findings": len(findings),
              "extra_findings_on_matched_items": len(findings) - len(unmatched) - len(matched),
              "pooled": count(truth, matched, len(others))}
    result["per_repository"] = {
        repo: count([i for i in truth if i["repo_id"] == repo], matched,
                    sum(o["repo_id"] == repo for o in others))
        for repo in sorted({i["repo_id"] for i in truth})}
    result["recall_per_category"] = {
        name: {"detected": sum(i["item_id"] in matched for i in items), "total": len(items)}
        for name, items in group_items(truth, "category", "positive")}
    result["fpr_per_category"] = {
        name: {"reported": sum(i["item_id"] in matched for i in items), "total": len(items)}
        for name, items in group_items(truth, "category", "negative")}
    result["recall_per_location"] = {
        name: {"detected": sum(i["item_id"] in matched for i in items), "total": len(items)}
        for name, items in group_items(truth, "location", "positive")}

    # Every mistake, for the error analysis (locations and rule names only).
    errors = []
    for item in truth:
        hit = item["item_id"] in matched
        if (item["label"] == "positive") != hit:
            errors.append({"error": "FP_lookalike" if hit else "FN", "item_id": item["item_id"],
                           "repo_id": item["repo_id"], "category": item["category"],
                           "commit_sha": item["commit_sha"], "file_path": item["file_path"],
                           "line_start": item["line_start"], "line_end": item["line_end"],
                           "rule_ids": " ".join(sorted(matched.get(item["item_id"], [])))})
    for other in others:
        errors.append({"error": "FP_other", "item_id": "", "category": "",
                       **{k: other[k] for k in ["repo_id", "commit_sha", "file_path",
                                                "line_start", "line_end"]},
                       "rule_ids": " ".join(sorted(other["rules"]))})
    result["errors"] = errors
    return result


# ------------------------------------------------------------ reports

ERROR_FIELDS = ["detector", "error", "item_id", "repo_id", "category", "commit_sha",
                "file_path", "line_start", "line_end", "rule_ids"]


def percent(value):
    return "n/a" if value is None else f"{100 * value:.1f}%"


def report_text(results, label):
    """A short Markdown summary of all detectors."""
    lines = [f"# {label}", "",
             "| Detector | TP | FP lookalike | FP other | FN | TN | Precision | Recall | F1 | Lookalike FPR |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for name, result in results.items():
        if result["status"] != "complete":
            lines.append(f"| {name} | {result['status']} |")
            continue
        for scope, m in [(name, result["pooled"])] + [
                (f"{name}, {repo}", m) for repo, m in result["per_repository"].items()]:
            lines.append(f"| {scope} | {m['TP']} | {m['FP_lookalike']} | {m['FP_other']} | {m['FN']} | "
                         f"{m['TN']} | {percent(m['precision'])} | {percent(m['recall'])} | "
                         f"{percent(m['f1'])} | {percent(m['lookalike_fpr'])} |")
    complete = {n: r for n, r in results.items() if r["status"] == "complete"}
    for title, key, field in [("Recall per category", "recall_per_category", "detected"),
                              ("Lookalikes reported (FPR per class)", "fpr_per_category", "reported"),
                              ("Recall per location", "recall_per_location", "detected")]:
        if not complete:
            break
        lines += ["", f"## {title}", "", "| | " + " | ".join(complete) + " |",
                  "|---" * (len(complete) + 1) + "|"]
        for group in next(iter(complete.values()))[key]:
            cells = [f"{r[key][group][field]}/{r[key][group]['total']}" for r in complete.values()]
            lines.append(f"| {group} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def write_csv(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n",
                                extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def read_decisions(path):
    """Read hand decisions: the finding columns plus "item_id" and "reason"."""
    if not path:
        return {}
    decisions = {}
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != normalize.FIELDS + ["item_id", "reason"]:
            raise ValueError("the decisions file needs the finding columns, item_id and reason")
        for row in reader:
            if finding_key(row) in decisions:
                raise ValueError("two decisions for the same finding")
            decisions[finding_key(row)] = (row["item_id"] or "", row["reason"] or "")
    return decisions


def load_findings(folder, detector):
    """Read one detector's findings and check that they really are its own."""
    findings = normalize.read_findings(folder / f"findings_{detector}.csv")
    if any(f["detector"] != detector for f in findings):
        raise ValueError(f"findings_{detector}.csv contains another detector's rows")
    return findings


def main():
    parser = argparse.ArgumentParser(description="Score scanner findings.")
    parser.add_argument("--split", choices=list(LABELS), required=True)
    parser.add_argument("--decisions", help="CSV with hand decisions for ambiguous findings")
    args = parser.parse_args()

    findings_dir = normalize.RESULTS_DIR / "raw_redacted" / args.split
    output = normalize.RESULTS_DIR / args.split
    output.mkdir(parents=True, exist_ok=True)

    if args.decisions and pathlib.Path(args.decisions).resolve() in [
            (output / name).resolve() for name in OUTPUT_FILES]:
        raise SystemExit("Copy the decisions file out of the results folder first.")
    for name in OUTPUT_FILES:   # invalidate first: old results must not survive a failed run
        (output / name).unlink(missing_ok=True)

    truth = read_truth(PROJECT_ROOT / "benchmark" / f"ground_truth_{args.split}.csv")
    if {row["split"] for row in truth} != {args.split}:
        raise ValueError("the ground truth belongs to another split")
    decisions = read_decisions(args.decisions)
    findings = {name: load_findings(findings_dir, name) for name in DETECTORS}
    known = {finding_key(f) for rows in findings.values() for f in rows}
    if set(decisions) - known:
        raise ValueError("a decision refers to a finding that does not exist")
    results = {name: evaluate(truth, rows, decisions) for name, rows in findings.items()}

    label = LABELS[args.split]
    (output / "metrics.json").write_text(
        json.dumps({"label": label, "results": results}, indent=2) + "\n", encoding="utf-8")
    text = report_text(results, label)
    (output / "metrics.md").write_text(text, encoding="utf-8")
    write_csv(output / "errors.csv", ERROR_FIELDS,
              [{"detector": n, **e} for n, r in results.items() for e in r.get("errors", [])])
    write_csv(output / "review_ambiguous.csv", normalize.FIELDS + ["item_id", "reason"],
              [f for r in results.values() for f in r["ambiguous"]])
    print(text)
    if any(r["status"] != "complete" for r in results.values()):
        raise SystemExit(f"Ambiguous findings need a decision: {output / 'review_ambiguous.csv'}")


if __name__ == "__main__":
    main()

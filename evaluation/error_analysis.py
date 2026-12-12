"""Explain every false positive and false negative of the final test run.

    .\\.venv\\Scripts\\python.exe evaluation/error_analysis.py

Reads results/test/errors.csv and the local synthetic repositories. Writes only
locations and properties (never a fixture value) to results/error_analysis/.
"Observed" is measured here; "explanation" is our reading of it, with a
certainty level. Changes nothing in results/test/.
"""

import collections
import csv
import math
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
for folder in ("benchmark", "scanners", "tests"):
    sys.path.insert(0, str(ROOT / folder))

import regex_scanner  # noqa: E402
from test_dataset import find_value, read_truth, recorded_lines  # noqa: E402

OUTPUT = ROOT / "results" / "error_analysis"
FIELDS = ["detector", "error", "item_id", "category", "file_type", "variable_name",
          "value_length", "entropy_bits", "rule_ids", "observed", "explanation", "certainty"]


def entropy(text):
    """Shannon entropy in bits per character (how varied the characters are)."""
    counts = collections.Counter(text)
    return -sum(n / len(text) * math.log2(n / len(text)) for n in counts.values())


def default_generic_rule():
    """(pattern, entropy threshold, rule ids) read from the Gitleaks program itself."""
    text = pathlib.Path(shutil.which("gitleaks")).read_bytes().decode("latin-1")
    start = text.index('id = "generic-api-key"')
    block = text[start:text.index("[[rules]]", start)]
    pattern = re.search(r"regex = '''(.*?)'''", block).group(1)
    threshold = float(re.search(r"entropy = ([\d.]+)", block).group(1))
    ids = re.findall(r'\[\[rules\]\]\s*\nid = "([^"]+)"', text)
    return re.compile(pattern, re.ASCII), threshold, ids


def generic_check(line, pattern, threshold):
    """Would the published generic rule accept this line? (matched, entropy ok)"""
    match = pattern.search(line)
    return (False, False) if not match else (True, entropy(match.group(1)) > threshold)


def explain(error, category, path, line, value, pattern, threshold, rule_ids):
    """(observed, explanation, certainty) for one error."""
    if error["detector"] == "baseline":
        reproduced = set(regex_scanner.matching_rules(line, path)) == set(error["rule_ids"].split())
        observed = f"rules fired: {error['rule_ids']}"
        cause = {"N1": "placeholder of 8+ characters after a keyword name",
                 "N2": "unquoted ${VAR} reference in a configuration file, read as a value",
                 "N4": "public example has the same format as a real credential",
                 "N5": "dummy value of 8+ characters after a keyword name"}[category]
        return (observed, cause + "; the baseline has no allowlist",
                "confirmed (rule code re-run on the line)" if reproduced else "uncertain")

    matched, random_enough = generic_check(line, pattern, threshold)
    if error["error"] == "FP_lookalike":
        if category == "N4":
            return (f"rule fired: {error['rule_ids']}",
                    "public example has a real token format", "likely (format match)")
        return (f"rule fired: {error['rule_ids']}; entropy above {threshold}: {random_enough}",
                "placeholder is varied enough to pass the generic rule's entropy test",
                "likely" if matched and random_enough else "uncertain")
    if category == "P6":
        return (f"no finding; generic rule pattern matches the line: {matched}",
                "likely: variable name lacks the generic rule's keywords, and no default rule id "
                "is for database connection strings",
                "likely (patterns of the other rules not examined one by one)"
                if not matched else "uncertain")
    if not matched:
        observed = f"no finding; generic rule pattern does not match (value ends in '{value[-1]}')"
        return (observed, "the pattern's value characters exclude ! # ? and need 10+ characters",
                "rule-based evidence (embedded rule text; not a complete internal trace)")
    if not random_enough:
        return (f"no finding; pattern matches but entropy is not above {threshold}",
                "human-like password is not random enough", "rule-based evidence (embedded rule text; not a complete internal trace)")
    return ("no finding although pattern and entropy would accept it",
            "perhaps an allowlist or stopword", "uncertain")


def main():
    pattern, threshold, ids = default_generic_rule()
    truth = {r["item_id"]: r for r in read_truth(ROOT / "benchmark" / "ground_truth_test.csv")}
    with open(ROOT / "results" / "test" / "errors.csv", newline="", encoding="utf-8") as handle:
        errors = list(csv.DictReader(handle))

    rows = []
    for error in errors:
        item = truth[error["item_id"]]   # there were no "FP other" errors
        repo = ROOT / "benchmark" / "generated" / item["repo_id"]
        lines = recorded_lines(repo, item, item["commit_sha"])
        value = find_value(lines, item["value_sha256"])
        line = lines[0]
        names = re.findall(r"[A-Za-z_]+", line[:line.index(value)])
        observed, explanation, certainty = explain(
            error, item["category"], item["file_path"], line, value, pattern, threshold, error["rule_ids"])
        row = {"detector": error["detector"], "error": error["error"], "item_id": item["item_id"],
               "category": item["category"], "file_type": item["file_path"].rsplit(".", 1)[-1],
               "variable_name": names[-1] if names else "", "value_length": len(value),
               "entropy_bits": f"{entropy(value):.2f}", "rule_ids": error["rule_ids"],
               "observed": observed, "explanation": explanation, "certainty": certainty}
        assert all(value not in str(cell) for cell in row.values() if len(value) > 8)
        rows.append(row)

    # Check the reading of the generic rule against every human-like password.
    agree = total = 0
    missed = {r["item_id"] for r in rows if r["detector"] == "gitleaks" and r["error"] == "FN"}
    for item in (r for r in truth.values() if r["category"] == "P7"):
        line = recorded_lines(ROOT / "benchmark" / "generated" / item["repo_id"], item,
                              item["commit_sha"])[0]
        total += 1
        agree += all(generic_check(line, pattern, threshold)) == (item["item_id"] not in missed)

    OUTPUT.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT / "error_analysis.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    groups = collections.Counter((r["detector"], r["error"], r["category"], r["explanation"],
                                  r["certainty"].split(" (")[0]) for r in rows)
    text = ["# Error analysis of the held-out test run", "",
            f"All {len(rows)} errors (no \"other\" false positives). Details: `error_analysis.csv`.", "",
            "| Detector | Error | Category | Count | Explanation | Certainty |", "|---|---|---|---|---|---|"]
    text += [f"| {d} | {e} | {c} | {n} | {x} | {y} |" for (d, e, c, x, y), n in sorted(groups.items())]
    text += ["", "## How far to trust this", "",
             f"- Gitleaks {len(ids)} default rules; its `generic-api-key` rule (entropy above {threshold}) "
             "was read from the installed program.",
             f"- Predicting P7 detection from that rule alone agrees with the observed result for "
             f"{agree} of {total} passwords.",
             "- Password explanations are rule-based evidence from one published rule, not a complete trace of "
             "Gitleaks' internal processing.",
             "- The database-string explanation is likely, not confirmed: other rules were not examined one by one.",
             "- Explanations were written by the AI and have not been reviewed by the team."]
    (OUTPUT / "summary.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    print("\n".join(text[4:]))


if __name__ == "__main__":
    main()

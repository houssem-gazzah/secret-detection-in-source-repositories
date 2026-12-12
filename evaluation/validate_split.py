"""Check a generated split against the methodology before it is scanned.

    .\\.venv\\Scripts\\python.exe evaluation/validate_split.py --split test

Reuses the Git-reading helpers of tests/test_dataset.py. Prints counts only.
"""

import argparse
import collections
import pathlib
import re
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
for folder in ("benchmark", "tests"):
    sys.path.insert(0, str(ROOT / folder))

import generate_dataset as generator  # noqa: E402
from test_dataset import FORMATS, added_lines, find_value, git, read_truth, recorded_lines  # noqa: E402

EXPECTED_REPOS = {"dev": 2, "test": 5}


def check(condition, message):
    if not condition:
        raise SystemExit(f"VALIDATION FAILED: {message}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=list(EXPECTED_REPOS), required=True)
    split = parser.parse_args().split
    truth_path = ROOT / "benchmark" / f"ground_truth_{split}.csv"
    rows = read_truth(truth_path)
    repos = [f"{split}_{n:02d}" for n in range(1, EXPECTED_REPOS[split] + 1)]
    n = len(repos)

    check(len(rows) == 57 * n, "total number of cases")
    check(len({r["item_id"] for r in rows}) == len(rows), "duplicate item_id")
    check({r["split"] for r in rows} == {split}, "split column")
    check(len({(r["repo_id"], r["file_path"]) for r in rows}) == len(rows), "shared file")
    counts = collections.Counter((r["repo_id"], r["category"], r["location"]) for r in rows)
    for repo_id in repos:
        for category in generator.POSITIVE_CATEGORIES:
            check(counts[repo_id, category, "head"] == 2, f"{repo_id} {category} head")
            check(counts[repo_id, category, "history_only"] == 2, f"{repo_id} {category} history")
        for category in generator.NEGATIVE_CATEGORIES:
            check(counts[repo_id, category, "head"] == 5, f"{repo_id} {category}")

    positive_values = []
    for repo_id in repos:
        repo = ROOT / "benchmark" / "generated" / repo_id
        check(git(repo, "rev-list", "--count", "--all").strip() == "50", f"{repo_id} commits")
        check(git(repo, "remote").strip() == "", f"{repo_id} has a remote")
        check(git(repo, "status", "--porcelain").strip() == "", f"{repo_id} not clean")
        head_files = set(git(repo, "ls-tree", "-r", "--name-only", "HEAD").splitlines())
        head_text = "".join(git(repo, "show", f"HEAD:{p}") for p in head_files)
        patches = git(repo, "log", "--all", "--patch", "--format=")
        added = "\n".join(line[1:] for line in patches.split("\n")
                          if line.startswith("+") and not line.startswith("+++"))
        for row in (r for r in rows if r["repo_id"] == repo_id):
            item = row["item_id"]
            value = find_value(recorded_lines(repo, row, row["commit_sha"]), row["value_sha256"])
            check(value is not None, f"{item} hash")
            wanted = set(range(int(row["line_start"]), int(row["line_end"]) + 1))
            check(wanted <= added_lines(repo, row["commit_sha"], row["file_path"]), f"{item} added lines")
            check((row["file_path"] in head_files) == (row["location"] == "head"), f"{item} location")
            if row["label"] == "positive":
                check(re.fullmatch(FORMATS[row["category"]], value), f"{item} format")
                check(added.count(value) == 1, f"{item} added more than once")
                check((value in head_text) == (row["location"] == "head"), f"{item} value at HEAD")
                positive_values.append(value)
    check(len(set(positive_values)) == len(positive_values), "repeated secret value")

    # Same seeds must give the same labels and commit IDs (temporary copy, then deleted).
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        again = pathlib.Path(folder)
        generator.generate_split(split, again / "repos", again / "truth.csv")
        check(read_truth(again / "truth.csv") == rows, "regeneration gives other ground truth")

    labels = collections.Counter(r["label"] for r in rows)
    places = collections.Counter(r["location"] for r in rows if r["label"] == "positive")
    print(f"VALID: {len(rows)} cases in {n} repositories; positives {labels['positive']}, "
          f"negatives {labels['negative']}; positives head {places['head']}, "
          f"history_only {places['history_only']}; per positive category "
          f"{len([r for r in rows if r['category'] == 'P1'])}, per negative class "
          f"{len([r for r in rows if r['category'] == 'N1'])}; 50 commits, no remotes; "
          "regeneration identical")


if __name__ == "__main__":
    main()

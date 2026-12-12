"""Common finding format, shared by both scanners and the scorer.

Why normalize? Gitleaks writes JSON with fields such as "RuleID" and
"StartLine"; our baseline is a Python script. To score them fairly, both are
converted to the same seven columns. None of the columns holds the secret
itself, so these files are safe to keep as evidence.
"""

import csv
import json
import os
import pathlib
import re

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS_DIR = PROJECT_ROOT / "results"

FIELDS = ["detector", "repo_id", "commit_sha", "file_path",
          "line_start", "line_end", "rule_id"]

DETECTORS = ["baseline", "gitleaks"]


class ScanError(RuntimeError):
    """A scan failed. Messages must never contain scanned content."""


def safe_message(error):
    """Text of our own errors; only the type name for any other error."""
    return str(error) if isinstance(error, ScanError) else type(error).__name__


# Both scanners give these same options to "git log -p": every commit, all refs.
LOG_OPTIONS = ["--all"]


def clean_git_environment():
    """Environment in which Git (and Gitleaks) ignore the user's own settings."""
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("GIT_", "GITLEAKS_"))}
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    return env


def make_finding(detector, repo_id, commit_sha, file_path, line_start, line_end, rule_id):
    """Check one finding and return it as a dictionary. Raises ValueError."""
    path = str(file_path).replace("\\", "/")
    # Messages name the field only, never the rejected text.
    if detector not in DETECTORS:
        raise ValueError(f"detector must be one of {DETECTORS}")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", str(repo_id or "")):
        raise ValueError("repo_id must use letters, digits, _ or -")
    if not rule_id:
        raise ValueError("rule_id must not be empty")
    if not re.fullmatch(r"[0-9a-f]{40}", str(commit_sha)):
        raise ValueError("commit_sha must be a 40-character commit ID")
    if not path or path.startswith("/") or ":" in path or ".." in path.split("/"):
        raise ValueError("file_path must be a relative path inside the repository")
    try:
        start, end = int(line_start), int(line_end)
    except (TypeError, ValueError):
        raise ValueError("line numbers must be integers") from None
    if start < 1 or end < start:
        raise ValueError(f"invalid line range {start}-{end}")
    return dict(zip(FIELDS, [detector, repo_id, commit_sha, path, start, end, rule_id]))


def from_gitleaks(report, repo_id):
    """Convert a parsed Gitleaks JSON report.

    Only five fields are read. "Secret", "Match", "Message", author names and
    all other fields are deliberately dropped.
    """
    if not isinstance(report, list):
        raise ValueError("a Gitleaks report must be a JSON list")
    findings = []
    for entry in report:
        try:
            findings.append(make_finding("gitleaks", repo_id, entry["Commit"], entry["File"],
                                         entry["StartLine"], entry["EndLine"], entry["RuleID"]))
        except KeyError as missing:
            raise ValueError(f"Gitleaks finding lacks the field {missing}") from None
    return findings


def write_findings(path, findings):
    """Write findings to CSV in a fixed order, so reruns give the same file."""
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = sorted(findings, key=lambda f: [f[name] for name in FIELDS])
    partial = path.with_name(path.name + ".partial")
    with open(partial, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(ordered)
    partial.replace(path)   # the final file appears only when it is complete


def read_findings(path):
    """Read and re-check a findings CSV."""
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != FIELDS:
            raise ValueError(f"{path}: expected the columns {FIELDS}")
        rows = list(reader)
    if any(None in row or None in row.values() for row in rows):
        raise ValueError(f"{path}: a row has the wrong number of columns")
    return [make_finding(**row) for row in rows]


def generated_repositories(split):
    """(name, path) of the repositories of a split that our generator made.

    The scanners only scan these, never any other folder on the computer.
    """
    config = json.loads((PROJECT_ROOT / "benchmark" / "dataset_config.json").read_text(encoding="utf-8"))
    repositories = []
    for entry in config["splits"][split]:
        path = PROJECT_ROOT / "benchmark" / "generated" / entry["name"]
        if not (path / ".git" / "cys5021_generated").is_file():
            raise SystemExit(f"Missing generated repository {path}. "
                             "Run benchmark/generate_dataset.py first.")
        repositories.append((entry["name"], path))
    return repositories

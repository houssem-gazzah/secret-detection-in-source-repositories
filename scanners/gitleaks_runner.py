"""Run Gitleaks 8.30.1 with its default configuration on the generated repositories.

    .\\.venv\\Scripts\\python.exe scanners/gitleaks_runner.py --split dev

Gitleaks' own report goes to results/raw_local/ (ignored by Git). Only the
location and rule of each finding are copied to results/raw_redacted/.
"""

import argparse
import json
import pathlib
import shutil
import subprocess
import tempfile

import normalize

EXPECTED_VERSION = "8.30.1"
REQUIRED_FLAGS = ["--log-opts", "--redact", "--report-format", "--report-path",
                  "--no-banner", "--exit-code", "--gitleaks-ignore-path"]

# Gitleaks uses exit code 1 both for "leaks found" (default) and for some
# errors. We ask for a different code for leaks, so the two cannot be confused.
# This changes only the exit code, not what is detected.
LEAKS_EXIT_CODE = 10

# Files that would silently change the default behaviour if present.
OVERRIDE_FILES = [".gitleaks.toml", ".gitleaksignore"]


class GitleaksError(normalize.ScanError):
    """Gitleaks did not complete a scan."""


def gitleaks_path():
    """Find Gitleaks and check its version and the options we rely on."""
    executable = shutil.which("gitleaks")
    if not executable:
        raise GitleaksError("Gitleaks is not on the PATH (see docs/environment.md).")
    version = subprocess.run([executable, "version"], capture_output=True, text=True).stdout.strip()
    if version != EXPECTED_VERSION:
        raise GitleaksError(f"Expected Gitleaks {EXPECTED_VERSION}, found another version.")
    help_text = subprocess.run([executable, "git", "--help"], capture_output=True, text=True).stdout
    missing = [flag for flag in REQUIRED_FLAGS if flag not in help_text]
    if missing:
        raise GitleaksError(f"'gitleaks git' lacks the options {missing}")
    return executable


def check_exit_code(code, log_text):
    """Return True if leaks were found, False if clean; raise on failure."""
    # An "ERR" line means the scan may be incomplete, even with a normal code.
    errors = [line for line in log_text.splitlines() if " ERR " in line or " FTL " in line]
    if code not in (0, LEAKS_EXIT_CODE) or errors:
        # The log text is not repeated: it may quote scanned content.
        raise GitleaksError(f"Gitleaks failed (exit code {code}, {len(errors)} error lines)")
    return code == LEAKS_EXIT_CODE


def scan_repository(repo, repo_id, report_path, executable=None):
    """Scan one repository, keep the raw report, return normalized findings."""
    repo = pathlib.Path(repo).resolve()
    report_path = pathlib.Path(report_path).resolve()
    if not (repo / ".git").is_dir():
        raise GitleaksError(f"{repo} is not a Git repository")
    present = [name for name in OVERRIDE_FILES if (repo / name).exists()]
    if present:
        raise GitleaksError(f"{repo} contains {present}; the default configuration "
                            "would not be used")
    executable = executable or gitleaks_path()
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.unlink(missing_ok=True)   # never read an old report by mistake

    # Run from an empty folder so that no ignore file of the project is picked up.
    with tempfile.TemporaryDirectory() as empty:
        command = [executable, "git", str(repo),
                   f"--log-opts={' '.join(normalize.LOG_OPTIONS)}",
                   "--redact", "--no-banner", "--no-color",
                   "--report-format", "json", "--report-path", str(report_path),
                   "--exit-code", str(LEAKS_EXIT_CODE),
                   "--gitleaks-ignore-path", empty]
        # clean_git_environment() also removes GITLEAKS_CONFIG and similar.
        try:
            result = subprocess.run(command, cwd=empty, capture_output=True, text=True,
                                    encoding="utf-8", errors="replace", timeout=600,
                                    env=normalize.clean_git_environment())
        except subprocess.TimeoutExpired:
            raise GitleaksError("Gitleaks did not finish within 600 seconds") from None
    found = check_exit_code(result.returncode, result.stdout + result.stderr)
    if not report_path.is_file():
        raise GitleaksError("Gitleaks finished without writing a report")
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
        findings = normalize.from_gitleaks(report, repo_id)
    except ValueError:
        raise GitleaksError("The Gitleaks report is not valid") from None
    if found != bool(findings):
        raise GitleaksError("Exit code and report disagree about findings")
    return findings


def main():
    parser = argparse.ArgumentParser(description="Run Gitleaks on the generated repositories.")
    parser.add_argument("--split", choices=["dev", "test"], required=True)
    args = parser.parse_args()

    output = normalize.RESULTS_DIR / "raw_redacted" / args.split / "findings_gitleaks.csv"
    output.unlink(missing_ok=True)   # a failed scan must not leave old findings

    executable = gitleaks_path()
    findings = []
    for repo_id, path in normalize.generated_repositories(args.split):
        raw = normalize.RESULTS_DIR / "raw_local" / args.split / f"gitleaks_{repo_id}.json"
        found = scan_repository(path, repo_id, raw, executable)
        print(f"{repo_id}: {len(found)} findings")
        findings += found
    normalize.write_findings(output, findings)
    print(f"Wrote {output.relative_to(normalize.PROJECT_ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except (normalize.ScanError, ValueError, OSError) as error:
        raise SystemExit(f"Gitleaks scan failed: {normalize.safe_message(error)}") from None

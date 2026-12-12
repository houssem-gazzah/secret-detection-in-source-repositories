"""The baseline: a plain regular-expression secret scanner (standard library only).

It reads every line that any commit ADDED ("git log -p --all") and applies a
few patterns. There is no entropy check and no allowlist. The patterns follow
public format descriptions; they are not copied from Gitleaks.

    .\\.venv\\Scripts\\python.exe scanners/regex_scanner.py --split dev

The findings contain locations and rule names only, never the matched text.
"""

import argparse
import pathlib
import re
import subprocess

import normalize

# Unquoted values are accepted only in configuration files. Elsewhere (program
# code, text, unknown types) unquoted text after "=" is not treated as a value.
CONFIG_SUFFIXES = {".env", ".yaml", ".yml", ".ini", ".cfg", ".conf", ".toml", ".properties"}


def is_config_file(file_path):
    """True for configuration files, including ".env" and ".env.local"."""
    path = pathlib.PurePosixPath(file_path)
    name = path.name.lower()
    return (path.suffix.lower() in CONFIG_SUFFIXES
            or name == ".env" or name.startswith(".env."))

# ------------------------------------------------------------ rules

PROVIDER_RULES = {
    # AWS IAM documentation: access key IDs start with AKIA (long-term) or
    # ASIA (temporary) and are 20 characters long.
    "aws-access-key-id": r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b",
    # GitHub documentation: token prefixes ghp_, gho_, ghu_, ghs_, ghr_.
    "github-token": r"\bgh[pousr]_[A-Za-z0-9]{36}\b",
    # Slack documentation: bot tokens start xoxb-, user tokens xoxp-.
    "slack-token": r"\bxox[bp]-\d{10,}-[0-9A-Za-z-]{20,}",
    # Stripe documentation: secret keys sk_..., restricted keys rk_...
    "stripe-secret-key": r"\b(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{16,}\b",
    # The first line of a PEM private key, e.g. "BEGIN RSA PRIVATE KEY".
    "private-key-header": r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----",
    # scheme://user:password@host
    "connection-string": r"\b[A-Za-z][A-Za-z0-9+.-]*://[^\s/:@\"']+:[^\s/@\"']+@[^\s/\"']+",
}
PROVIDER_RULES = {name: re.compile(pattern) for name, pattern in PROVIDER_RULES.items()}

# The generic rule: NAME = VALUE or NAME: VALUE, where NAME contains a keyword.
NAME = (r"(?i:password|passwd|pwd|secret|token|api[_-]?key)"   # the keyword
        r"[A-Za-z0-9_-]*"                                      # rest of the name
        r"[\"']?\s*[=:]\s*")                                   # closing quote, = or :
QUOTED_ASSIGNMENT = re.compile(NAME + r"(?:\"[^\"]{8,}\"|'[^']{8,}')")
UNQUOTED_ASSIGNMENT = re.compile(NAME + r"[^\s\"']{8,}")


def matching_rules(line, file_path):
    """Return the identifiers of the rules that match one line."""
    rules = [name for name, pattern in PROVIDER_RULES.items() if pattern.search(line)]
    if QUOTED_ASSIGNMENT.search(line) or (is_config_file(file_path)
                                          and UNQUOTED_ASSIGNMENT.search(line)):
        rules.append("generic-assignment")
    return ["baseline-" + name for name in rules]


# ------------------------------------------------------------ Git history

COMMIT_MARK = "\x01"   # a character that normal patch lines never start with
HUNK_HEADER = re.compile(r"^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def parse_patch(text):
    """Yield (commit_sha, file_path, line_number, line) for every added line.

    A hunk header "@@ -10,2 +12,3 @@" says: 2 old lines are replaced, and the
    3 new lines start at line 12. We count those lines, so a line of file
    content that happens to start with "+++" is not mistaken for a header.
    """
    commit = path = None
    old_left = new_left = number = 0
    for line in text.split("\n"):
        if old_left > 0 or new_left > 0:          # inside a hunk: file content
            if line.startswith("+"):
                if path is not None:
                    yield commit, path, number, line[1:].rstrip("\r")
                number += 1
                new_left -= 1
            elif line.startswith("-"):
                old_left -= 1
            elif line.startswith(" "):
                number += 1
                old_left -= 1
                new_left -= 1
            continue                              # e.g. "\ No newline at end of file"
        if line.startswith(COMMIT_MARK):
            commit, path = line[1:], None
        elif line.startswith("diff --git "):
            path = None
        elif line.startswith("+++ "):
            target = line[4:].rstrip("\t\r")
            if target.startswith('"'):
                raise normalize.ScanError("unsupported quoted file name in the Git history")
            path = None if target == "/dev/null" else target.removeprefix("b/")
        else:
            header = HUNK_HEADER.match(line)
            if header:
                old_left = int(header.group(1) or 1)
                number = int(header.group(2))
                new_left = int(header.group(3) or 1)


def read_history(repo):
    """Run "git log -p" on the whole history and return the patch text."""
    command = ["git", "-C", str(repo), "-c", "core.quotepath=false", "log", "-p", "-U0",
               "--no-color", "--no-ext-diff", "--no-textconv",
               "--src-prefix=a/", "--dst-prefix=b/",
               f"--format={COMMIT_MARK}%H", *normalize.LOG_OPTIONS]
    result = subprocess.run(command, capture_output=True,
                            env=normalize.clean_git_environment())
    if result.returncode != 0:   # Git's message is not repeated: it may quote content
        raise normalize.ScanError(f"git log failed (exit code {result.returncode})")
    return result.stdout.decode("utf-8", errors="replace")


def scan_repository(repo, repo_id):
    """Scan one repository and return normalized findings."""
    findings = []
    for commit, path, number, line in parse_patch(read_history(repo)):
        for rule in matching_rules(line, path):
            findings.append(normalize.make_finding("baseline", repo_id, commit, path,
                                                   number, number, rule))
    return findings


def main():
    parser = argparse.ArgumentParser(description="Regex baseline secret scanner.")
    parser.add_argument("--split", choices=["dev", "test"], required=True)
    args = parser.parse_args()

    output = normalize.RESULTS_DIR / "raw_redacted" / args.split / "findings_baseline.csv"
    output.unlink(missing_ok=True)   # a failed scan must not leave old findings

    findings = []
    for repo_id, path in normalize.generated_repositories(args.split):
        found = scan_repository(path, repo_id)
        print(f"{repo_id}: {len(found)} findings")
        findings += found
    normalize.write_findings(output, findings)
    print(f"Wrote {output.relative_to(normalize.PROJECT_ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except (normalize.ScanError, ValueError, OSError) as error:
        raise SystemExit(f"Baseline scan failed: {normalize.safe_message(error)}") from None

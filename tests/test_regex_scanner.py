"""Tests for the regex baseline.

The example values are written by hand here (split with "+" so this file holds
no token-shaped text); they do not come from the benchmark generator.
"""

import pathlib
import subprocess
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scanners"))

import normalize  # noqa: E402
import regex_scanner  # noqa: E402

A36 = "a1B2c3D4e5F6" * 3


def rules(line, path="config/a.env"):
    return set(regex_scanner.matching_rules(line, path))


@pytest.mark.parametrize("line, rule", [
    ("id = " + "AKIA" + "ABCDEFGH23456723", "baseline-aws-access-key-id"),           # P1
    ("t = " + "ghp_" + A36, "baseline-github-token"),                                # P2
    ("t = " + "xoxb-" + "1" * 12 + "-" + "2" * 13 + "-" + "a" * 24, "baseline-slack-token"),  # P3
    ("k = " + "sk_live_" + "Ab3" * 8, "baseline-stripe-secret-key"),                 # P4
    ("-----BEGIN " + "RSA PRIVATE KEY-----", "baseline-private-key-header"),         # P5
    ("url = " + "mysql://app:" + "Pw9xPw9x@db.example:3306/x", "baseline-connection-string"),  # P6
    ("password = Harbor4821#", "baseline-generic-assignment"),                       # P7
    ("api_key: " + "Zx9" * 11, "baseline-generic-assignment"),                       # P8
], ids=[f"P{n}" for n in range(1, 9)])   # keep token-shaped text out of test names
def test_each_positive_category_has_a_rule(line, rule):
    assert rule in rules(line)


@pytest.mark.parametrize("line, path", [
    ('PASSWORD = "Harbor4821!"', "src/a.py"),
    ("const apiKey = 'abcdefgh1234';", "src/a.js"),
    ('  "client_secret": "abcdefgh1234",', "config/a.json"),
    ("DB_PASSWORD=Harbor4821?", "config/a.env"),
    ("access_token: abcdefgh1234", "config/a.yaml"),
    ("smtp_password = Harbor4821.", "config/a.ini"),
    ('api_key = "abcdefgh1234"', "config/a.ini"),
])
def test_quoted_and_unquoted_assignments(line, path):
    assert "baseline-generic-assignment" in rules(line, path)


@pytest.mark.parametrize("line, path", [
    ('password = "test"', "src/a.py"),                  # shorter than 8 characters
    ("password: short12", "config/a.yaml"),
    ('PASSWORD = os.getenv("DB_PASSWORD")', "src/a.py"),  # code, not a value
    ("const token = process.env.TOKEN;", "src/a.js"),
    ("timeout_seconds: 300000000", "config/a.yaml"),    # no keyword
    ("build_commit = 0123456789abcdef0123456789abcdef01234567", "config/a.ini"),
])
def test_some_harmless_lines_are_not_reported(line, path):
    assert rules(line, path) == set()


@pytest.mark.parametrize("path", [".env", "a/.env.local", "a/x.yml", "a/x.toml", "a/x.properties"])
def test_unquoted_values_count_in_configuration_files(path):
    assert "baseline-generic-assignment" in rules("DB_PASSWORD=Harbor4821?", path)


@pytest.mark.parametrize("path", ["a.py", "a.sh", "notes.md", "a.txt", "Dockerfile", "a.json"])
def test_unquoted_values_do_not_count_elsewhere(path):
    assert rules("DB_PASSWORD=Harbor4821?", path) == set()


def test_known_false_alarms_are_accepted_behaviour():
    """A pure regex has no allowlist, so it also reports placeholders."""
    assert rules("password: changeme", "config/a.yaml")
    assert rules("password: ${DB_PASSWORD}", "config/a.yaml")


PATCH = """\x01""" + "a" * 40 + """

diff --git a/one.txt b/one.txt
index 111..222 100644
--- a/one.txt
+++ b/one.txt
@@ -2 +2 @@ context text
-old second line
+new second line
@@ -5,0 +6,2 @@
+++ looks like a header but is content
+last
\\ No newline at end of file
diff --git a/gone.txt b/gone.txt
deleted file mode 100644
--- a/gone.txt
+++ /dev/null
@@ -1,2 +0,0 @@
-removed one
-removed two
diff --git a/my file.txt b/my file.txt
new file mode 100644
--- /dev/null
+++ b/my file.txt\t
@@ -0,0 +1 @@
+hello
"""


def test_patch_parser_handles_hunks_and_ignores_metadata():
    added = [(path, number, line) for _, path, number, line in regex_scanner.parse_patch(PATCH)]
    assert added == [("one.txt", 2, "new second line"),
                     ("one.txt", 6, "++ looks like a header but is content"),
                     ("one.txt", 7, "last"),
                     ("my file.txt", 1, "hello")]


def test_history_scan_reports_the_introducing_commit_and_line(tmp_path):
    def git(*args):
        return subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=T",
                               "-c", "user.email=t@example.invalid", "-c", "core.autocrlf=false",
                               *args], capture_output=True, text=True, check=True,
                              env=normalize.clean_git_environment()).stdout.strip()

    git("init", "--quiet")
    (tmp_path / "app.env").write_bytes(b"A=1\nDB_PASSWORD=Harbor4821!\n")
    git("add", "."), git("commit", "-qm", "one")
    first = git("rev-parse", "HEAD")
    (tmp_path / "app.env").unlink()                  # the secret is now history only
    git("add", "-A"), git("commit", "-qm", "two")

    findings = regex_scanner.scan_repository(tmp_path, "tmp")
    assert [(f["commit_sha"], f["file_path"], f["line_start"], f["rule_id"]) for f in findings] == [
        (first, "app.env", 2, "baseline-generic-assignment")]
    assert set(findings[0]) == set(normalize.FIELDS)   # no matched text is kept

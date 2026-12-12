"""Tests for the Gitleaks runner, on small temporary repositories only."""

import json
import pathlib
import random
import string
import subprocess
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scanners"))

import gitleaks_runner as runner  # noqa: E402
import normalize  # noqa: E402

# A fake, random GitHub-shaped token, built at run time.
TOKEN = "ghp_" + "".join(random.Random(7).choices(string.ascii_letters + string.digits, k=36))


def make_repo(folder, text):
    folder.mkdir()
    (folder / "app.env").write_bytes(text.encode("utf-8"))
    for args in (["init", "--quiet"], ["add", "."], ["commit", "-qm", "one"]):
        subprocess.run(["git", "-C", str(folder), "-c", "user.name=T",
                        "-c", "user.email=t@example.invalid", *args],
                       check=True, capture_output=True, env=normalize.clean_git_environment())
    return folder


def test_clean_repository_is_not_an_error(tmp_path):
    repo = make_repo(tmp_path / "repo", "TIMEOUT=30\n")
    assert runner.scan_repository(repo, "tmp", tmp_path / "raw.json") == []


def test_repository_with_findings_is_not_an_error(tmp_path):
    repo = make_repo(tmp_path / "repo", f"A=1\nGITHUB_TOKEN={TOKEN}\n")
    findings = runner.scan_repository(repo, "tmp", tmp_path / "raw.json")
    assert {(f["file_path"], f["line_start"], f["line_end"]) for f in findings} == {("app.env", 2, 2)}
    assert TOKEN not in json.dumps(findings)
    assert TOKEN not in (tmp_path / "raw.json").read_text(encoding="utf-8")   # --redact


def test_environment_configuration_cannot_replace_the_defaults(tmp_path, monkeypatch):
    config = tmp_path / "empty.toml"
    config.write_text('[[rules]]\nid = "nothing"\nregex = "zzzzzzzzzz"\n', encoding="utf-8")
    monkeypatch.setenv("GITLEAKS_CONFIG", str(config))
    repo = make_repo(tmp_path / "repo", f"GITHUB_TOKEN={TOKEN}\n")
    assert runner.scan_repository(repo, "tmp", tmp_path / "raw.json")


@pytest.mark.parametrize("name", runner.OVERRIDE_FILES)
def test_override_files_in_the_target_are_refused(tmp_path, name):
    repo = make_repo(tmp_path / "repo", "A=1\n")
    (repo / name).write_text("", encoding="utf-8")
    with pytest.raises(runner.GitleaksError, match="default configuration"):
        runner.scan_repository(repo, "tmp", tmp_path / "raw.json")


def test_a_folder_that_is_not_a_repository_fails(tmp_path):
    with pytest.raises(runner.GitleaksError, match="not a Git repository"):
        runner.scan_repository(tmp_path, "tmp", tmp_path / "raw.json")


def test_exit_codes():
    assert runner.check_exit_code(0, "12:00 INF no leaks found") is False
    assert runner.check_exit_code(runner.LEAKS_EXIT_CODE, "12:00 WRN leaks found: 1") is True
    for code, log in [(1, ""), (126, "unknown flag"), (0, "12:00 ERR git failed")]:
        with pytest.raises(runner.GitleaksError):
            runner.check_exit_code(code, log)


def test_sanitized_output_keeps_only_approved_fields():
    report = [{"RuleID": "r", "Commit": "a" * 40, "File": "dir\\a.py", "StartLine": 3,
               "EndLine": 4, "Secret": TOKEN, "Match": TOKEN, "Message": TOKEN, "Author": "x"}]
    (finding,) = normalize.from_gitleaks(report, "tmp")
    assert list(finding) == normalize.FIELDS
    assert finding["file_path"] == "dir/a.py" and finding["line_end"] == 4
    assert TOKEN not in str(finding)


@pytest.mark.parametrize("change", [
    {"commit_sha": "xyz"}, {"file_path": "../x"}, {"file_path": "C:/x"},
    {"line_start": 0}, {"line_start": 5, "line_end": 4}, {"rule_id": ""},
    {"detector": "other"}, {"repo_id": "../x"}, {"repo_id": ""},
])
def test_malformed_findings_are_rejected(change):
    good = {"detector": "baseline", "repo_id": "r", "commit_sha": "a" * 40, "file_path": "a.py",
            "line_start": 1, "line_end": 1, "rule_id": "x"}
    with pytest.raises(ValueError):
        normalize.make_finding(**{**good, **change})


def test_error_messages_do_not_repeat_scanned_text():
    with pytest.raises(runner.GitleaksError) as failure:
        runner.check_exit_code(1, f"12:00 ERR could not read {TOKEN}")
    assert TOKEN not in str(failure.value)
    with pytest.raises(ValueError) as failure:
        normalize.make_finding("baseline", "r", "a" * 40, "a", TOKEN, 1, "x")
    assert TOKEN not in str(failure.value) and failure.value.__suppress_context__
    assert normalize.safe_message(OSError(TOKEN)) == "OSError"


@pytest.mark.parametrize("module", ["gitleaks_runner", "regex_scanner"])
def test_a_failed_scan_removes_old_findings(module, tmp_path, monkeypatch):
    scanner = __import__(module)
    old = tmp_path / "raw_redacted" / "dev" / f"findings_{module.replace('regex_scanner', 'baseline').replace('_runner', '')}.csv"
    old.parent.mkdir(parents=True)
    old.write_text("stale", encoding="utf-8")

    def fail(*_args):
        raise normalize.ScanError("boom")

    monkeypatch.setattr(normalize, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(normalize, "generated_repositories", fail)
    monkeypatch.setattr(runner, "gitleaks_path", fail)
    monkeypatch.setattr(sys, "argv", [module, "--split", "dev"])
    with pytest.raises(normalize.ScanError):
        scanner.main()
    assert not old.exists()


def test_missing_report_field_is_rejected():
    with pytest.raises(ValueError, match="lacks the field"):
        normalize.from_gitleaks([{"RuleID": "r"}], "tmp")

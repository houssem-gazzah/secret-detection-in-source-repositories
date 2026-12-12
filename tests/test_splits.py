"""Split selection, the freeze gate and stop-on-failure behaviour.

No held-out repository is ever generated here: repository creation is replaced
by a function that fails the test if it is reached.
"""

import json
import pathlib
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
for folder in ("benchmark", "scanners", "evaluation"):
    sys.path.insert(0, str(ROOT / folder))

import generate_dataset as generator  # noqa: E402
import gitleaks_runner  # noqa: E402
import normalize  # noqa: E402
import regex_scanner  # noqa: E402
import score  # noqa: E402


def git(repo, *args):
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=T", "-c", "user.email=t@example.invalid",
                    "-c", "core.autocrlf=false", *args], check=True, capture_output=True,
                   env=normalize.clean_git_environment())


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A tiny stand-in project holding the frozen file names, not yet tagged."""
    for name in generator.FROZEN_FILES:
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_bytes(b"line one\nline two\n")
    git(tmp_path, "init", "--quiet")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "one")
    monkeypatch.setattr(generator, "PROJECT_ROOT", tmp_path)

    def forbidden(*_args, **_kwargs):
        raise AssertionError("a held-out repository would have been generated")

    monkeypatch.setattr(generator, "generate_repository", forbidden)
    return tmp_path


def test_configured_splits():
    splits = json.loads(generator.CONFIG_PATH.read_text(encoding="utf-8"))["splits"]
    assert [r["name"] for r in splits["test"]] == [f"test_{n:02d}" for n in range(1, 6)]
    seeds = [r["seed"] for split in splits.values() for r in split]
    assert len(seeds) == len(set(seeds)) == 7


def test_test_split_is_blocked_without_the_tag(project):
    with pytest.raises(SystemExit, match="blocked"):
        generator.generate_split("test", project / "out", project / "truth.csv", replace=True)
    assert not (project / "out").exists() and not (project / "truth.csv").exists()


def test_freeze_gate_compares_files_with_the_tag(project):
    git(project, "tag", generator.FREEZE_TAG)
    generator.require_freeze()
    frozen = project / "scanners" / "regex_scanner.py"
    frozen.write_bytes(b"line one\r\nline two\r\n")      # line endings only
    generator.require_freeze()
    frozen.write_bytes(b"line one\nchanged\n")
    with pytest.raises(SystemExit, match="regex_scanner.py"):
        generator.require_freeze()
    frozen.unlink()
    with pytest.raises(SystemExit, match="regex_scanner.py"):
        generator.require_freeze()


@pytest.mark.parametrize("scanner, detector", [(regex_scanner, "baseline"),
                                               (gitleaks_runner, "gitleaks")])
def test_one_failed_repository_stops_the_run(scanner, detector, tmp_path, monkeypatch):
    calls = []

    def scan(_path, repo_id, *_args):
        calls.append(repo_id)
        if repo_id == "test_02":
            raise normalize.ScanError("boom")
        return []

    monkeypatch.setattr(normalize, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(normalize, "generated_repositories",
                        lambda split: [(f"{split}_0{n}", tmp_path) for n in (1, 2, 3)])
    monkeypatch.setattr(scanner, "scan_repository", scan)
    monkeypatch.setattr(gitleaks_runner, "gitleaks_path", lambda: "unused")
    monkeypatch.setattr(sys, "argv", ["x", "--split", "test"])
    with pytest.raises(normalize.ScanError):
        scanner.main()
    assert calls == ["test_01", "test_02"]
    assert not (tmp_path / "raw_redacted" / "test" / f"findings_{detector}.csv").exists()


def test_old_metrics_are_removed_even_if_inputs_cannot_be_read(tmp_path, monkeypatch):
    output = tmp_path / "test"
    output.mkdir()
    for name in score.OUTPUT_FILES:
        (output / name).write_text("stale", encoding="utf-8")
    monkeypatch.setattr(normalize, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(score, "PROJECT_ROOT", tmp_path)        # no ground truth there
    monkeypatch.setattr(sys, "argv", ["score.py", "--split", "test"])
    with pytest.raises(FileNotFoundError):
        score.main()
    assert not any((output / name).exists() for name in score.OUTPUT_FILES)

"""The pre-commit hook, tried with real commits in temporary demo repositories."""

import os
import pathlib
import random
import string
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "prevention"))

import demo  # noqa: E402

TOKEN = "ghp_" + "".join(random.Random(11).choices(string.ascii_letters + string.digits, k=36))
SECRET = f"GITHUB_TOKEN={TOKEN}\n"
FOUND = "possible secret"


@pytest.fixture
def repo(tmp_path):
    folder = demo.make_demo_repo(tmp_path / "repo")
    demo.install_hook(folder)
    return folder


def stage(repo, path, text):
    demo.write(repo, path, text)
    assert demo.git(repo, "add", path).returncode == 0


def test_clean_commit_is_allowed_and_secret_is_blocked(repo):
    stage(repo, "a.env", "A=1\n")
    assert demo.try_commit(repo) == (True, "")
    stage(repo, "b.env", SECRET)
    created, reason = demo.try_commit(repo)
    assert not created and FOUND in reason and TOKEN not in reason


def test_unstaged_and_untracked_secrets_are_not_scanned(repo):
    stage(repo, "a.env", "A=1\n")
    demo.write(repo, "settings.ini", "[app]\n" + SECRET)   # tracked, changed, not staged
    demo.write(repo, "untracked.env", SECRET)
    assert demo.try_commit(repo) == (True, "")


def test_the_staged_version_is_scanned_not_the_working_file(repo):
    stage(repo, "a.env", SECRET)
    demo.write(repo, "a.env", "A=1\n")                     # cleaned, but not staged again
    created, reason = demo.try_commit(repo)
    assert not created and FOUND in reason


@pytest.mark.parametrize("name", [".gitleaks.toml", ".gitleaksignore"])
def test_override_files_block(repo, name):
    stage(repo, "a.env", "A=1\n")
    demo.write(repo, name, "")
    created, reason = demo.try_commit(repo)
    assert not created and "default configuration" in reason


def test_environment_configuration_is_ignored(repo, tmp_path):
    config = tmp_path / "empty.toml"
    config.write_text('[[rules]]\nid = "none"\nregex = "zzzzzzzzzz"\n', encoding="utf-8")
    stage(repo, "a.env", SECRET)
    env = dict(demo.normalize.clean_git_environment(), GITLEAKS_CONFIG=str(config))
    created, reason = demo.try_commit(repo, env=env)
    assert not created and FOUND in reason


@pytest.mark.parametrize("script, message", [
    ('echo 0.0.1', "8.30.1 is required"),
    ('[ "$1" = version ] && { echo 8.30.1; exit 0; }; exit 2', "failed (exit code 2)"),
    ('[ "$1" = version ] && { echo 8.30.1; exit 0; }; echo "1PM ERR git failed"; exit 0',
     "reported an error"),
])
def test_scanner_failures_block(repo, tmp_path, script, message):
    fake = tmp_path / "bin" / "gitleaks"            # a stand-in program, first on the PATH
    fake.parent.mkdir()
    fake.write_bytes(f"#!/bin/sh\n{script}\n".encode())
    fake.chmod(0o755)
    stage(repo, "a.env", "A=1\n")
    env = demo.normalize.clean_git_environment()
    env["PATH"] = str(fake.parent) + os.pathsep + env["PATH"]
    created, reason = demo.try_commit(repo, env=env)
    assert not created and message in reason


def test_missing_gitleaks_blocks(repo):
    stage(repo, "a.env", "A=1\n")
    env = demo.normalize.clean_git_environment()
    env["PATH"] = os.pathsep.join(p for p in env["PATH"].split(os.pathsep)
                                  if not any((pathlib.Path(p) / n).is_file()
                                             for n in ("gitleaks", "gitleaks.exe")))
    created, reason = demo.try_commit(repo, env=env)
    assert not created and "not found" in reason


def test_hook_is_refused_outside_demo_repositories():
    with pytest.raises(SystemExit, match="not a demo repository"):
        demo.install_hook(ROOT)
    assert not (ROOT / ".git" / "hooks" / "pre-commit").exists()

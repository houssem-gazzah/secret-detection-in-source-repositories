"""Test the pre-commit hook in throw-away synthetic repositories.

    .\\.venv\\Scripts\\python.exe prevention/demo.py

Makes one temporary repository per case, installs the hook there, and tries a
real "git commit". The hook is never installed in the project itself.
"""

import csv
import json
import os
import pathlib
import random
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
for folder in ("benchmark", "scanners"):
    sys.path.insert(0, str(ROOT / folder))

import generate_dataset as generator  # noqa: E402
import normalize  # noqa: E402

HOOK = ROOT / "prevention" / "pre-commit"
OUTPUT = ROOT / "results" / "prevention"
MARKER = "cys5021_demo"
SEED = 401               # fixtures for this experiment only
MEASURED_RUNS = 5


def git(repo, *args, env=None):
    """Run Git in a demo repository without the user's own Git settings."""
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace",
                          env=env or normalize.clean_git_environment())


def write(repo, path, text):
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(text.encode("utf-8"))


def make_demo_repo(folder):
    """A new repository with one normal commit, marked as a demo."""
    folder.mkdir(parents=True)
    for args in (["init", "--quiet", "--template="], ["config", "user.name", "Demo"],
                 ["config", "user.email", "demo@example.invalid"],
                 ["config", "core.autocrlf", "false"], ["config", "core.hooksPath", ".git/hooks"]):
        assert git(folder, *args).returncode == 0
    (folder / ".git" / MARKER).write_text("demo repository\n", encoding="utf-8")
    write(folder, "settings.ini", "[app]\ntimeout = 30\n")
    git(folder, "add", ".")
    assert git(folder, "commit", "-qm", "Initial commit").returncode == 0
    return folder


def install_hook(repo):
    """Copy the hook into a demo repository; refuse any other repository."""
    if not (repo / ".git" / MARKER).is_file():
        raise SystemExit(f"Refusing to install the hook: {repo} is not a demo repository.")
    target = repo / ".git" / "hooks" / "pre-commit"
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(HOOK.read_bytes().replace(b"\r\n", b"\n"))   # sh needs LF
    target.chmod(0o755)


def head(repo):
    return git(repo, "rev-parse", "HEAD").stdout.strip()


def try_commit(repo, env=None):
    """Try to commit what is staged. Returns (created, reason if blocked)."""
    before = head(repo)
    result = git(repo, "commit", "-qm", "Update configuration", env=env)
    created = head(repo) != before
    if created != (result.returncode == 0):
        raise SystemExit("git commit result and HEAD disagree")
    reason = "" if created else next(
        (line for line in result.stderr.splitlines() if line.startswith("pre-commit:")), "other error")
    return created, reason


def cases():
    """One new fixture for each category, then one clean change."""
    rng = random.Random(SEED)
    names = [(c, w) for c in generator.COMPONENTS for w in generator.FILE_WORDS]
    rng.shuffle(names)
    examples = rng.sample(generator.doc_examples(), 5)
    for category in generator.POSITIVE_CATEGORIES + generator.NEGATIVE_CATEGORIES:
        item = generator.build_item(category, names, examples, rng)
        yield category, item["label"], item["path"], item["content"]
    yield "clean", "clean", "notes.txt", "A normal change.\n"


def block_cases(folder):
    rows = []
    for category, label, path, content in cases():
        repo = make_demo_repo(folder / category)
        install_hook(repo)
        write(repo, path, content)
        assert git(repo, "add", "--all").returncode == 0
        created, reason = try_commit(repo)
        if not created and "possible secret" not in reason:
            raise SystemExit(f"{category}: blocked by a failure, not a finding: {reason}")
        rows.append({"case": category, "label": label, "file_type": path.rsplit(".", 1)[-1],
                     "commit_created": "yes" if created else "no",
                     "outcome": "allowed" if created else "blocked"})
    return rows


def latency(folder):
    """Wall-clock time of "git commit" with and without the hook (warm-up + 5 each)."""
    repos = {"without_hook": make_demo_repo(folder / "plain"),
             "with_hook": make_demo_repo(folder / "hooked")}
    install_hook(repos["with_hook"])
    rows = []
    for run in range(MEASURED_RUNS + 1):                 # run 0 is the warm-up
        for name, repo in repos.items():
            write(repo, "notes.txt", f"change number {run}\n")
            git(repo, "add", "notes.txt")
            start = time.perf_counter()
            created, reason = try_commit_timed(repo)
            seconds = time.perf_counter() - start
            if not created:
                raise SystemExit(f"timing commit failed ({name}): {reason}")
            rows.append({"variant": name, "run": run, "kind": "measured" if run else "warmup",
                         "seconds": f"{seconds:.6f}"})
    return rows


def try_commit_timed(repo):
    """Only the "git commit" command itself (no extra Git calls in the timing)."""
    result = git(repo, "commit", "-qm", "Update notes")
    return result.returncode == 0, result.stderr.strip()[-200:]


def write_csv(name, rows):
    with open(OUTPUT / name, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name in ("cases.csv", "timing_raw.csv", "summary.json"):
        (OUTPUT / name).unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temporary:
        rows = block_cases(pathlib.Path(temporary) / "cases")
        times = latency(pathlib.Path(temporary) / "timing")
    write_csv("cases.csv", rows)
    write_csv("timing_raw.csv", times)

    def blocked(label):
        group = [r for r in rows if r["label"] == label]
        return {"blocked": sum(r["outcome"] == "blocked" for r in group), "total": len(group)}

    medians = {v: statistics.median(float(t["seconds"]) for t in times
                                    if t["variant"] == v and t["kind"] == "measured")
               for v in ("without_hook", "with_hook")}
    summary = {"positives": blocked("positive"), "lookalikes": blocked("negative"),
               "clean": blocked("clean"),
               "median_commit_seconds": {k: round(v, 3) for k, v in medians.items()},
               "added_seconds": round(medians["with_hook"] - medians["without_hook"], 3),
               "fixture_seed": SEED, "gitleaks": "8.30.1", "os": os.name}
    (OUTPUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(" ".join(f"{r['case']}={r['outcome']}" for r in rows))
    print(json.dumps(summary))


if __name__ == "__main__":
    main()

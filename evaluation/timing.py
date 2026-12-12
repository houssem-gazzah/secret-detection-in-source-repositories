"""Scan-time experiment (methodology section 8). Not part of the frozen files.

    .\\.venv\\Scripts\\python.exe evaluation/timing.py --prepare   # build the ~1,000-commit repository
    .\\.venv\\Scripts\\python.exe evaluation/timing.py --run       # 1 warm-up + 5 measured runs

One measurement = wall-clock time (time.perf_counter) from starting a scanner
process until it has exited with its report written. The baseline process is
"python timing.py --worker", which calls the frozen scan_repository().
"""

import argparse
import csv
import json
import os
import pathlib
import platform
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scanners"))
sys.path.insert(0, str(ROOT / "benchmark"))

OUTPUT = ROOT / "results" / "test"
TIMING_REPO = ("timing_01", 301)     # name, seed; used for timing only
TIMING_COMMITS = 1000
MEASURED_RUNS = 5
DETECTORS = ["baseline", "gitleaks"]


def worker(repo, output):
    """One baseline scan, as its own process."""
    import normalize
    import regex_scanner
    repo = pathlib.Path(repo)
    normalize.write_findings(output, regex_scanner.scan_repository(repo, repo.name))


def prepare():
    import generate_dataset as generator
    generator.require_freeze()
    name, seed = TIMING_REPO
    repo = ROOT / "benchmark" / "generated" / name
    if repo.exists():
        raise SystemExit(f"{repo} already exists")
    config = json.loads(generator.CONFIG_PATH.read_text(encoding="utf-8"))
    config["commits_per_repository"] = TIMING_COMMITS
    generator.generate_repository(repo, name, seed, "timing", config)
    print(f"{name}: {generator.run_git(repo, 'rev-list', '--count', '--all')} commits, "
          f"HEAD {generator.run_git(repo, 'rev-parse', 'HEAD')}")


def command_for(detector, repo, folder):
    """The process to time, its report file and its accepted exit codes."""
    if detector == "baseline":
        report = folder / "baseline.csv"
        return [sys.executable, str(pathlib.Path(__file__).resolve()), "--worker",
                str(repo), str(report)], report, (0,)
    import gitleaks_runner as runner
    import normalize
    report = folder / "gitleaks.json"
    ignore = folder / "empty"
    ignore.mkdir(exist_ok=True)
    # Same options as scanners/gitleaks_runner.py.
    return [runner.gitleaks_path(), "git", str(repo),
            f"--log-opts={' '.join(normalize.LOG_OPTIONS)}", "--redact", "--no-banner",
            "--no-color", "--report-format", "json", "--report-path", str(report),
            "--exit-code", str(runner.LEAKS_EXIT_CODE),
            "--gitleaks-ignore-path", str(ignore)], report, (0, runner.LEAKS_EXIT_CODE)


def count_findings(detector, report):
    if detector == "baseline":
        with open(report, newline="", encoding="utf-8") as handle:
            return sum(1 for _ in csv.DictReader(handle))
    return len(json.loads(report.read_text(encoding="utf-8")))


def measure(detector, repo):
    """Time one scan. Any failure stops the whole experiment."""
    import normalize
    with tempfile.TemporaryDirectory() as name:
        folder = pathlib.Path(name)
        command, report, accepted = command_for(detector, repo, folder)
        start = time.perf_counter()
        result = subprocess.run(command, cwd=folder, capture_output=True,
                                env=normalize.clean_git_environment())
        seconds = time.perf_counter() - start
        if result.returncode not in accepted or b" ERR " in result.stderr or not report.is_file():
            raise SystemExit(f"Timing stopped: {detector} failed on {repo.name} "
                             f"(exit code {result.returncode})")
        return seconds, count_findings(detector, report)


def environment():
    def output(*command):
        return subprocess.run(command, capture_output=True, text=True).stdout.strip()

    hardware = output("powershell", "-NoProfile", "-Command",
                      "$c=Get-CimInstance Win32_Processor; "
                      "$m=(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory; "
                      "\"$($c.Name)|$($c.NumberOfCores)|$($c.NumberOfLogicalProcessors)|$m\"")
    cpu, cores, logical, memory = hardware.split("|")
    return {"os": platform.platform(), "cpu": cpu, "physical_cores": int(cores),
            "logical_processors": int(logical), "ram_bytes": int(memory),
            "python": platform.python_version(), "git": output("git", "--version"),
            "gitleaks": output("gitleaks", "version"),
            "note": "Background load and power settings were not controlled."}


def run():
    repositories = [f"test_{n:02d}" for n in range(1, 6)] + [TIMING_REPO[0]]
    paths = [ROOT / "benchmark" / "generated" / name for name in repositories]
    missing = [p.name for p in paths if not (p / ".git" / "cys5021_generated").is_file()]
    if missing:
        raise SystemExit(f"Missing generated repositories: {missing}")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "environment.json").write_text(json.dumps(environment(), indent=2) + "\n",
                                             encoding="utf-8")
    times = {}
    with open(OUTPUT / "timing_raw.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["repo_id", "detector", "run", "kind", "seconds", "findings"])
        for repo in paths:
            for number in range(MEASURED_RUNS + 1):       # run 0 is the warm-up
                for detector in DETECTORS:                # one after the other, never parallel
                    seconds, findings = measure(detector, repo)
                    kind = "warmup" if number == 0 else "measured"
                    writer.writerow([repo.name, detector, number, kind, f"{seconds:.6f}", findings])
                    handle.flush()
                    if number:
                        times.setdefault((repo.name, detector), []).append((seconds, findings))
    with open(OUTPUT / "timing_summary.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["repo_id", "detector", "median_seconds", "min_seconds", "max_seconds",
                         "findings"])
        for (repo_id, detector), values in times.items():
            if len({f for _, f in values}) != 1:
                raise SystemExit(f"{detector} findings changed between runs on {repo_id}")
            seconds = [s for s, _ in values]
            row = [repo_id, detector, f"{statistics.median(seconds):.3f}",
                   f"{min(seconds):.3f}", f"{max(seconds):.3f}", values[0][1]]
            writer.writerow(row)
            print(*row)


def main():
    parser = argparse.ArgumentParser()
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--prepare", action="store_true")
    action.add_argument("--run", action="store_true")
    action.add_argument("--worker", nargs=2, metavar=("REPO", "OUTPUT"))
    args = parser.parse_args()
    if args.worker:
        worker(*args.worker)
    elif args.prepare:
        prepare()
    else:
        run()


if __name__ == "__main__":
    main()

"""Environment checks for the CYS5021 secret-detection project.

Run from the project root, with the virtual environment activated:

    python -m pytest tests/test_environment.py -v

These tests only check that the tools are installed and usable.
They do not generate a benchmark and do not scan any repository.
"""

import importlib
import pathlib
import re
import shutil
import subprocess
import sys

import pytest

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent

# Gitleaks version planned in docs/environment.md (update both places together).
EXPECTED_GITLEAKS_VERSION = "8.30.1"


def run(command):
    """Run a command and return its combined output as text."""
    result = subprocess.run(command, capture_output=True, text=True, timeout=60)
    return result.returncode, (result.stdout + result.stderr).strip()


def read_requirements():
    """Read 'name==version' lines from requirements.txt into a dict."""
    pinned = {}
    for line in (PROJECT_ROOT / "requirements.txt").read_text().splitlines():
        line = line.split("#")[0].strip()
        if "==" in line:
            name, version = line.split("==")
            pinned[name.strip().lower()] = version.strip()
    return pinned


# ---------------------------------------------------------------- Python

def test_python_version_is_3_11_or_newer():
    print("Python:", sys.version)
    assert sys.version_info >= (3, 11)


@pytest.mark.parametrize("package", ["pandas", "matplotlib", "pytest"])
def test_required_package_imports_with_pinned_version(package):
    module = importlib.import_module(package)
    pinned = read_requirements()
    print(f"{package}: installed {module.__version__}, pinned {pinned.get(package)}")
    assert package in pinned, f"{package} is missing from requirements.txt"
    assert module.__version__ == pinned[package]


def test_matplotlib_can_save_a_figure_without_a_screen(tmp_path):
    import matplotlib
    matplotlib.use("Agg")  # draw to files only; no window needed
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots()
    ax.bar(["Gitleaks", "Baseline"], [1, 2])
    out = tmp_path / "check.png"
    fig.savefig(out)
    plt.close(fig)
    assert out.stat().st_size > 0


# ---------------------------------------------------------------- Git

def test_git_is_installed():
    assert shutil.which("git"), "Git is not on the PATH"
    code, output = run(["git", "--version"])
    print(output)
    assert code == 0 and output.startswith("git version")


# ---------------------------------------------------------------- Gitleaks

def test_gitleaks_is_installed():
    assert shutil.which("gitleaks"), (
        "Gitleaks is not on the PATH. Install it as described in docs/environment.md."
    )


def test_gitleaks_has_the_pinned_version():
    if not shutil.which("gitleaks"):
        pytest.fail("Gitleaks is not installed (see test_gitleaks_is_installed).")
    code, output = run(["gitleaks", "version"])
    print(output)
    found = re.search(r"\d+\.\d+\.\d+", output)
    assert code == 0 and found, "Could not read the Gitleaks version"
    assert found.group() == EXPECTED_GITLEAKS_VERSION


def test_gitleaks_supports_git_history_scanning_options():
    if not shutil.which("gitleaks"):
        pytest.fail("Gitleaks is not installed (see test_gitleaks_is_installed).")
    code, output = run(["gitleaks", "git", "--help"])
    print(output)
    assert code == 0
    for option in ["--log-opts", "--redact", "--report-format", "--report-path", "--no-banner"]:
        assert option in output, f"Option {option} not found in 'gitleaks git --help'"

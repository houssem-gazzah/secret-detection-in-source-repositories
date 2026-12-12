# Environment Setup (Phase 02)

**Status:** Environment **verified on the team's local Windows computer**
(Python 3.12.3, pandas, matplotlib, pytest, Git 2.48.1, Gitleaks 8.30.1):
`9 passed, 0 failed` (Section 5). Section 2 keeps the earlier cloud check
(`6 passed, 3 failed`) as a historical record only.
Last updated: 2026-12-12.

---

## 1. Two different environments

| | AI execution environment | Team's local computer |
|---|---|---|
| What it is | A temporary Linux machine where the AI assistant (Claude) prepared the project files and ran the checks below | The computer(s) the team will use for the real experiment |
| Who controls it | Anthropic's cloud workspace; the team cannot log in to it | The team |
| Used for the final results? | **No.** It only prepared and checked the setup | **Yes.** All benchmark, scanning and timing runs happen here |
| Access to the internet | Limited. github.com and the Go module proxy were blocked, so Gitleaks could not be downloaded | Normal |

In Phases 01–02 the AI assistant (claude.ai) had **no access** to the team's
computer. From Phase 02.2 on, the team uses **Claude Code** (a local AI coding
assistant in VS Code) on its own Windows computer; the local checks in
Section 5 were run there, with the team's permission.

## 2. Historical record: earlier check in the AI cloud environment (not used for results)

*This section is kept unchanged as a record of Phase 02. It describes a
temporary Linux machine, not the team's computer. The current, verified
environment is in Section 5.*

| Item | Command | Actual output |
|------|---------|---------------|
| Operating system | `cat /etc/os-release` | Ubuntu 24.04.5 LTS, x86_64 |
| Hardware | `nproc`, `free -h`, `/proc/cpuinfo` | 2 CPU cores, 7.8 GiB RAM, Intel Xeon @ 2.10GHz |
| Python used for the project | `python3.12 -m venv .venv` → `.venv/bin/python --version` | `Python 3.12.3` |
| pandas | `pip list` | `3.1.2` |
| matplotlib | `pip list` | `3.11.2` |
| pytest | `pip list` | `9.2.0` |
| numpy (installed automatically by pandas/matplotlib) | `pip list` | `2.5.5` (not a direct dependency) |
| Git | `git --version` | `git version 2.43.0` |
| Gitleaks | `which gitleaks` | **not installed** |
| Gitleaks download from github.com | `curl -sSIL https://github.com/gitleaks/gitleaks/releases/latest` | `HTTP/1.1 403 Forbidden` (blocked by the environment's proxy) |
| Gitleaks via Go module proxy | `curl https://proxy.golang.org/...` | `Could not resolve host: proxy.golang.org` (blocked) |

### Environment test results (`python -m pytest tests/test_environment.py -v`)

```
tests/test_environment.py::test_python_version_is_3_11_or_newer PASSED
tests/test_environment.py::test_required_package_imports_with_pinned_version[pandas] PASSED
tests/test_environment.py::test_required_package_imports_with_pinned_version[matplotlib] PASSED
tests/test_environment.py::test_required_package_imports_with_pinned_version[pytest] PASSED
tests/test_environment.py::test_matplotlib_can_save_a_figure_without_a_screen PASSED
tests/test_environment.py::test_git_is_installed PASSED
tests/test_environment.py::test_gitleaks_is_installed FAILED
tests/test_environment.py::test_gitleaks_has_the_pinned_version FAILED
tests/test_environment.py::test_gitleaks_supports_git_history_scanning_options FAILED
========================= 3 failed, 6 passed in 3.80s ==========================
```

The 3 failures were expected: Gitleaks could not be installed in the AI cloud
environment. **On the team's computer all 9 tests pass** (Section 5).

### Git in the AI environment

- The project copy in the cloud was initialised as a local repository
  (`git init -b main`). That repository stayed in the cloud environment and
  was **not** part of the files the team copied to its computer.
- **No commit was made.** No remote was configured. No global Git setting was
  changed.
- The AI environment already had its own global Git identity. It was **not**
  used for this project. The team sets its own identity locally (Section 4.3).
- The **local** repository on the team's computer is described in Section 5.

## 3. Pinned versions

| Tool | Version | Where it is pinned | Verified? |
|------|---------|-------------------|-----------|
| Python | 3.12 (3.11 also acceptable) | This file; `tests/test_environment.py` checks ≥ 3.11 | Cloud: 3.12.3. **Local: yes (3.12.3)** |
| pandas | 3.1.2 | `requirements.txt` | Cloud: yes. **Local: yes** |
| matplotlib | 3.11.2 | `requirements.txt` | Cloud: yes. **Local: yes** |
| pytest | 9.2.0 | `requirements.txt` | Cloud: yes. **Local: yes** |
| Git | any recent 2.x | Recorded, not pinned | Cloud: 2.43.0. **Local: 2.48.1.windows.1** |
| Gitleaks | **8.30.1** | This file; `EXPECTED_GITLEAKS_VERSION` in `tests/test_environment.py` | Cloud: not installed. **Local: yes (8.30.1, installed with WinGet, see Section 4.2 and D-023)** |

If the team decides to use a different Gitleaks version, they change it in
**both** places and record the change in `decision_log.md`.

## 4. Setup on the team's computer (reference instructions)

*Done on the team's Windows computer; results in Section 5. These
instructions are kept so the setup can be repeated on another machine.*

### 4.1 Python environment

Linux / macOS:

```bash
cd secret-detection
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
cd secret-detection
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

`venv` creates a private folder (`.venv`) with its own Python and libraries,
so the project does not affect other software on the computer.

### 4.2 Gitleaks 8.30.1 (official release)

> **What the team actually did (Windows):** Gitleaks 8.30.1 was installed with
> **WinGet**, the Windows package manager (package `Gitleaks.Gitleaks`), not
> with the manual zip download below. WinGet downloads the official release
> file and checks it against the SHA-256 hash written in its package
> manifest; it refuses to install if the hashes differ. The **manual
> comparison with the official `gitleaks_8.30.1_checksums.txt` file was not
> performed.** The SHA-256 of the installed executable is recorded in
> Section 5, so the report can state exactly which program produced the
> results. Decision recorded as D-023 in `decision_log.md`.

Official release page: <https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1>.
Download **two files**: the archive for your system and
`gitleaks_8.30.1_checksums.txt`.

| System | Archive name |
|--------|-------------|
| Linux (x86-64) | `gitleaks_8.30.1_linux_x64.tar.gz` |
| macOS (Apple silicon) | `gitleaks_8.30.1_darwin_arm64.tar.gz` |
| macOS (Intel) | `gitleaks_8.30.1_darwin_x64.tar.gz` |
| Windows (64-bit) | the `windows_x64` zip listed on the release page (check the exact name there) |

**Linux / macOS:**

```bash
VERSION=8.30.1
FILE=gitleaks_${VERSION}_linux_x64.tar.gz   # change for macOS
curl -LO https://github.com/gitleaks/gitleaks/releases/download/v${VERSION}/${FILE}
curl -LO https://github.com/gitleaks/gitleaks/releases/download/v${VERSION}/gitleaks_${VERSION}_checksums.txt

# 1) Verify the download: the two hashes printed must be identical
sha256sum ${FILE}                    # macOS: shasum -a 256 ${FILE}
grep ${FILE} gitleaks_${VERSION}_checksums.txt

# 2) Install
tar -xzf ${FILE} gitleaks
mkdir -p ~/.local/bin && mv gitleaks ~/.local/bin/   # make sure ~/.local/bin is on your PATH

# 3) Record version and binary checksum
gitleaks version
sha256sum ~/.local/bin/gitleaks      # macOS: shasum -a 256 ~/.local/bin/gitleaks
gitleaks git --help
```

**Windows (PowerShell):** download the two files from the release page, then:

```powershell
Get-FileHash .\gitleaks_8.30.1_windows_x64.zip -Algorithm SHA256   # use the real file name
Select-String "windows_x64" .\gitleaks_8.30.1_checksums.txt          # hashes must match
Expand-Archive .\gitleaks_8.30.1_windows_x64.zip -DestinationPath C:\tools\gitleaks
# Add C:\tools\gitleaks to your user PATH, open a new terminal, then:
gitleaks version
Get-FileHash C:\tools\gitleaks\gitleaks.exe -Algorithm SHA256
gitleaks git --help
```

**Why two checksums?** The official `checksums.txt` covers the downloaded
**archive**. Comparing it proves the download is authentic. We also record the
checksum of the extracted **binary**, so the report states exactly which
program produced the results.

### 4.3 Git

```bash
git --version
cd secret-detection
git init -b main                                  # if the folder is not yet a repository
git config user.name  "Your Name"                 # repository-only setting (no --global)
git config user.email "you@example.edu"
git add . && git commit -m "Phase 02: project structure and environment"
```

- Use your **own** name; each member commits their own work. This also
  documents individual contributions.
- **Never** commit or push `benchmark/generated/` or `results/raw_local/`
  (already in `.gitignore`).

### 4.4 Run the environment test

```bash
python -m pytest tests/test_environment.py -v
```

Expected: `9 passed`. Paste the real output in Section 5.

## 5. Local verification record (team's Windows computer)

Values below are actual command outputs, collected by Claude Code on the
team's computer on 2026-12-12. The team still has to confirm them
("to be confirmed by team").

| Item | Value | Who checked | Date |
|------|-------|-------------|------|
| Operating system and version | Microsoft Windows 10 Professionnel (Pro), version 10.0.19045, 64-bit | Claude Code (local), to be confirmed by team | 2026-12-12 |
| CPU | Intel(R) Core(TM) i5-7300U CPU @ 2.60GHz — 2 physical cores, 4 logical processors | Claude Code (local), to be confirmed by team | 2026-12-12 |
| RAM | 8 GB installed (7.88 GB usable as reported by Windows) | Claude Code (local), to be confirmed by team | 2026-12-12 |
| `python --version` (inside .venv) | `Python 3.12.3` | Claude Code (local), to be confirmed by team | 2026-12-12 |
| `git --version` | `git version 2.48.1.windows.1` | Claude Code (local), to be confirmed by team | 2026-12-12 |
| `gitleaks version` | `8.30.1` | Claude Code (local), to be confirmed by team | 2026-12-12 |
| SHA-256 of downloaded archive = official checksums.txt? (yes/no) | **Not done as described in 4.2.** Gitleaks was installed with WinGet (package `Gitleaks.Gitleaks`), not from the manual zip download. WinGet checks the download against the hash in its own package manifest | Claude Code (local), to be confirmed by team | 2026-12-12 |
| SHA-256 of `gitleaks` binary | `17157E2EE8B76FC8B1D8BEE607A250E34B8A8023C8BC81822D4B5EE4D78FCB7C` (file: `%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gitleaks.Gitleaks_Microsoft.Winget.Source_8wekyb3d8bbwe\gitleaks.exe`) | Claude Code (local), to be confirmed by team | 2026-12-12 |
| `gitleaks git --help` lists `--log-opts`, `--redact`, `--report-format`, `--report-path` (yes/no) | yes (checked by `test_gitleaks_supports_git_history_scanning_options`, which also checks `--no-banner`) | Claude Code (local), to be confirmed by team | 2026-12-12 |
| `pytest tests/test_environment.py` result | **9 passed, 0 failed** (`9 passed in 3.47s`; an earlier local run by the team: 9 passed in 12.41 s) | Claude Code (local), to be confirmed by team | 2026-12-12 |
| Local Git repository | Initialised on branch `main`; repository-local `user.name` / `user.email` set by the team; **no commits yet; no remote** | Claude Code (local), to be confirmed by team | 2026-12-12 |
| `.gitignore` check (`git check-ignore`) | `.venv/`, `benchmark/generated/` and `results/raw_local/` are ignored; `results/raw_redacted/` is tracked (as intended, D-017) | Claude Code (local), to be confirmed by team | 2026-12-12 |

Commands used for the hardware rows (PowerShell, read-only):
`Get-CimInstance Win32_OperatingSystem`, `Get-CimInstance Win32_Processor`,
`Get-CimInstance Win32_ComputerSystem`, `Get-CimInstance Win32_PhysicalMemory`.

## 6. Notes for later phases

- **Windows line endings:** the benchmark generator must set
  `core.autocrlf=false` inside each generated repository. Otherwise Windows
  may change line endings, and commit IDs would differ from the ones on other
  machines.
- **Timing runs** must happen on the team's computer, which is recorded in
  `results/environment.json`, never in the AI environment.

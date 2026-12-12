# Secret Detection in Source Repositories

CYS5021 Cybersecurity — Term Project, Topic 07 (Master's).
Team: [Member 1] · [Member 2] · [Member 3] *(team to complete)*

**Project status:** Phase 05 complete: detectors frozen (`baseline-v1.0`) and
the final experiment run on the five held-out repositories; results are in
[`results/test/`](results/test/). Instructor approval obtained (confirmed by the
student, D-024). Phase 06 added the error analysis
([`results/error_analysis/`](results/error_analysis/summary.md)) and a
pre-commit hook ([`prevention/`](prevention/README.md)). The final report and
presentation are not done.
Environment: Windows, Python 3.12.3, Git 2.48.1, Gitleaks 8.30.1 (see
[docs/environment.md](docs/environment.md)).

## What this project does

Developers sometimes commit passwords, API keys or private keys into Git, and
Git keeps them in its history even after they are deleted. We compare two ways
of finding such secrets:

- **Gitleaks**, an established open-source secret scanner (default settings);
- **a simple regular-expression scanner** that we write ourselves (the
  baseline).

Both tools scan **synthetic** Git repositories that we generate. They contain
**fake** secrets and harmless lookalikes, with ground truth known by
construction. We measure precision, recall, F1, false-positive rate, results
per secret type and per location (current files vs history only), and scan
time. We also test a pre-commit hook that blocks secrets before they are
committed.

**Safety rules:**

- No real credentials are used.
- No third-party repository is scanned.
- Generated repositories are never pushed online.

## Folder structure

```
secret-detection/
├── README.md              this file
├── requirements.txt       Python dependencies (pinned versions)
├── .gitignore             files Git must not track
├── docs/                  research documents (proposal, threat model, method,
│                          literature, references, decision log, AI-use log,
│                          environment)
├── benchmark/             generator of synthetic repositories + ground truth
│   └── generated/         generated repositories, ignored by Git
├── scanners/              regex baseline, Gitleaks runner, common finding format
├── evaluation/            scoring script (analysis charts: later)
├── results/               (later) tables, charts, environment record
│   ├── raw_redacted/      (later) redacted scanner reports, kept as evidence
│   └── raw_local/         (later) scratch output, ignored by Git
├── prevention/            (later) pre-commit hook
├── tests/                 automated tests (pytest)
├── report/                (later) final report
└── presentation/          (later) slides and speaking notes
```

Empty folders contain a `.gitkeep` file, because Git does not track empty
folders.

## Installation

Full instructions, including Windows and how to verify the Gitleaks download,
are in [docs/environment.md](docs/environment.md). Short version (Linux or
macOS; Windows steps are in docs/environment.md):

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
# install Gitleaks 8.30.1 from the official release page (see docs/environment.md)
python -m pytest tests/test_environment.py -v      # expected: 9 passed
```

## Key documents

| Document | Content |
|----------|---------|
| [docs/research_proposal.md](docs/research_proposal.md) | Short proposal for instructor approval |
| [docs/experimental_methodology.md](docs/experimental_methodology.md) | Full experimental design (v0.3) |
| [docs/threat_model.md](docs/threat_model.md) | Assets, attackers, scope |
| [docs/literature_review.md](docs/literature_review.md) · [docs/references.bib](docs/references.bib) | Related work and references |
| [docs/environment.md](docs/environment.md) | Tool versions and verification record |
| [docs/decision_log.md](docs/decision_log.md) · [docs/ai_usage_log.md](docs/ai_usage_log.md) | Design decisions and AI assistance |

## Reproduction

Generate and check the development dataset (Windows PowerShell, from the
project root):

```powershell
.\.venv\Scripts\python.exe benchmark/generate_dataset.py --split dev
.\.venv\Scripts\python.exe -m pytest tests/test_dataset.py -v
.\.venv\Scripts\python.exe -m pytest -v          # all tests
```

Add `--replace` to the first command to rebuild existing repositories. Details:
[docs/dataset_documentation.md](docs/dataset_documentation.md). 

Scan and score the development repositories:

```powershell
.\.venv\Scripts\python.exe scanners/regex_scanner.py --split dev
.\.venv\Scripts\python.exe scanners/gitleaks_runner.py --split dev
.\.venv\Scripts\python.exe evaluation/score.py --split dev
```

See [docs/scanner_documentation.md](docs/scanner_documentation.md). Charts and
analysis will be added later.

Final experiment (after the freeze tag; the generator refuses without it):

```powershell
.\.venv\Scripts\python.exe benchmark/generate_dataset.py --split test
.\.venv\Scripts\python.exe evaluation/validate_split.py --split test
.\.venv\Scripts\python.exe scanners/regex_scanner.py --split test
.\.venv\Scripts\python.exe scanners/gitleaks_runner.py --split test
.\.venv\Scripts\python.exe evaluation/score.py --split test
.\.venv\Scripts\python.exe evaluation/timing.py --prepare
.\.venv\Scripts\python.exe evaluation/timing.py --run
.\.venv\Scripts\python.exe evaluation/analyze.py
```

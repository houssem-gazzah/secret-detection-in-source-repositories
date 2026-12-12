# Secret Detection in Source Repositories

CYS5021 Cybersecurity — Term Project, Topic 07 (Master's).
Team: [Member 1] · [Member 2] · [Member 3] *(team to complete)*

**Project status:** Phase 02 (environment setup) complete. The environment is
verified on the team's local Windows computer (Python 3.12.3, Git
2.48.1.windows.1, Gitleaks 8.30.1 installed with WinGet): environment tests
**9 passed, 0 failed**. An earlier check in the AI cloud environment gave 6
passed, 3 failed only because Gitleaks could not be installed there (see
[docs/environment.md](docs/environment.md)). The project is a local Git
repository (branch `main`, no commits yet, no remote).
**Instructor approval of the research plan: pending.** The benchmark
generator, scanners, evaluation and pre-commit hook are **not implemented
yet**, and no experiment has been run.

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
├── benchmark/             (later) generator of synthetic repositories + ground truth
│   └── generated/         (later) generated repositories, ignored by Git
├── scanners/              (later) regex baseline and Gitleaks runner
├── evaluation/            (later) scoring and analysis scripts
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

The exact commands (generate → scan → score → analyse) will be added here
once those parts are implemented.

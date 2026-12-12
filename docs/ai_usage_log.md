# AI Usage Log

The assignment requires disclosure of models, versions, access dates, prompts,
generated artifacts and human corrections. Add one row per AI-assisted task.

| Date | Phase | Model (version) | Access | Task / prompt summary | Artifacts produced | Human review and corrections |
|------|-------|-----------------|--------|-----------------------|--------------------|------------------------------|
| 2026-12-11 | 1 | Claude Opus 5.5 (`claude-opus-5-5`, Anthropic) | claude.ai | Phase 1 "Research and Experimental Design" prompt (structured JSON brief with tasks R1–R10); literature search and metadata verification by web search | `research_proposal.md`, `threat_model.md`, `experimental_methodology.md`, `literature_review.md`, `references.bib`, `decision_log.md`, this log | **TODO (team):** review every document, read the cited papers, confirm or correct claims, record changes here |
| 2026-12-12 | 1 | Claude Opus 5.5 (`claude-opus-5-5`, Anthropic) | claude.ai | Team instruction to simplify (descriptive statistics, beginner-manageable scope) | Revised all Phase 1 documents to v0.2; removed one reference (Dietterich 1998) no longer needed | **TODO (team):** review the simplified design |
| 2026-12-11 → 2026-12-12 | 01, 02 | ChatGPT (OpenAI) — **model/version of these earlier sessions not recorded; may differ from the later GPT-6.2 sessions; team to fill in if known** | **Team to fill in** | Used by the team to plan the project and to write the structured phase briefs given to Claude (Phase 01 brief, simplification instruction, Phase 02 brief), and to review the Phase 1 documents. The Phase 02 correction list (task E2) came from that review | Phase briefs, review comments | **Team to describe** which suggestions were accepted or changed |
| 2026-12-12 | 02 | Claude Opus 5.5 (`claude-opus-5-5`, Anthropic) | claude.ai | Phase 02 brief: inspect workspace, apply documentation corrections, prepare the environment, create the structure and environment tests | Corrected Phase 1 documents (v0.3), `README.md`, `requirements.txt`, `.gitignore`, `docs/environment.md`, `tests/test_environment.py`, folder structure; commands run and outputs recorded in `docs/environment.md` | **Pending (team):** review; run the local checks in `docs/environment.md` |
| 2026-12-12 | 02.2 | Claude Opus 5.5 (`claude-opus-5-5`, Anthropic) | Claude Code (VS Code extension), on the team's local Windows computer | Phase 02.2 brief: inspect the local workspace, run the environment checks, record the Gitleaks binary SHA-256, report inconsistencies. No Phase 03 work | Filled the local verification record (Section 5) in `docs/environment.md`; this row. No other files changed | **Pending (team):** confirm the recorded values; decide on the open points (no `.git` folder yet; Gitleaks installed via WinGet; empty `benchmark/generate_dataset.py`) |
| 2026-12-12 | 02.2, 02.3 | ChatGPT **GPT-6.2** (OpenAI), as reported by the team | ChatGPT web interface (as reported by the team) | Reviewed the Phase 02.2 and 02.3 results and prepared the Phase 02.3 brief (final environment corrections C1–C6) and the Phase 03 brief (benchmark generator, B0–B5) | Phase 02.3 and Phase 03 briefs | **Team to describe** which suggestions were accepted or changed |
| 2026-12-12 | 02.3 | Claude Opus 5.5 (`claude-opus-5-5`, Anthropic) | Claude Code (VS Code extension), on the team's local Windows computer | Phase 02.3 brief: check the local Git repository, document the WinGet installation of Gitleaks, collect CPU/RAM/OS, correct outdated documentation, update this log, re-run the environment tests. No Phase 03 work | Edited `README.md`, `docs/environment.md`, `docs/decision_log.md` (D-023), `docs/experimental_methodology.md` (one status sentence), this log. Read-only commands only for Git and hardware; no Git setting changed, nothing staged or committed | **Pending (team):** review all edits and confirm the recorded values |
| 2026-12-12 | 03 | Claude Opus 5.5 (`claude-opus-5-5`) and Claude Sonnet 5.5 (`claude-sonnet-5-5`), Anthropic: the session model was switched during the phase | Claude Code (VS Code extension), local Windows computer | Phase 03 brief (prepared with ChatGPT GPT-6.2 via the web interface): initial commit, synthetic benchmark generator, dev dataset, validation tests, documentation | Initial commit `7a44154` (made after student approval); `benchmark/generate_dataset.py`, `benchmark/dataset_config.json`, `benchmark/ground_truth_dev.csv`, `tests/test_dataset.py`, `pytest.ini`, `docs/dataset_documentation.md`, `results/dev_validation_summary.md`, updates to README and docs. Two bugs found by the tests and fixed by the AI (see validation summary) | **Pending (team):** review the code, the data and D-026. Student confirmed instructor approval (D-024) and approved the initial commit |

## Roles

| Who | Role in this project |
|-----|----------------------|
| **ChatGPT** (OpenAI; GPT-6.2 for the Phase 02.2–02.3 review and prompt preparation; earlier versions not recorded) | Helped the team plan the project, write the structured phase briefs, and review AI-produced documents |
| **Claude** (Anthropic; Claude Opus 5.5, `claude-opus-5-5`) | Phases 01–02: drafted the research documents and project structure on claude.ai (cloud). Phases 02.2–02.3: Claude Code ran checks and edited documentation on the team's computer, only within the given brief |
| **Students** | Own the research question and all decisions; installed the software (Python, Git, Gitleaks via WinGet); created the local Git repository and set its identity; give each brief and approve the changes. **Which documents each student has reviewed, and which papers they have read, is not recorded yet (team to fill in).** |

## Verification notes for Phase 1

- **Verified by the AI on publisher, arXiv, DOI or official pages:** titles,
  authors, venues and years for all 15 references.
- **Not yet confirmed:** some DOIs and page numbers (the SecretBench DOI was confirmed via Crossref on 2026-12-12). These are marked in
  `references.bib` with a `note` field.
- **Only abstracts and metadata were checked:** paper summaries in
  `literature_review.md` are based on abstracts and publisher or metadata
  pages, not full texts. The team must check them against the full papers.
- **No human verification is recorded yet.** Neither the reading of the papers nor the review of the documents by the team has been confirmed.
- **No experiment has been run.** None of the documents contains results. Environment checks were run first in the AI cloud environment (6 passed, 3 failed) and then on the team's local Windows computer (9 passed, 0 failed); see `environment.md`.

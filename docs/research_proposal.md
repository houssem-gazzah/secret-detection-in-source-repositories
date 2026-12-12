# Research Proposal — Secret Detection in Source Repositories

| | |
|---|---|
| **Course** | CYS5021 Cybersecurity (Master's), Term Project |
| **Topic** | 07 — Secret Detection in Source Repositories (Secure Software and Supply Chain) |
| **Team** | [Member 1 — name, student no.] · [Member 2 — name, student no.] · [Member 3 — name, student no.] |
| **Version / date** | Draft v0.3 (simplified, corrected) — 2026-12-12 |
| **Status** | **Instructor approval: PENDING.** Not yet confirmed as submitted or approved; update this line when it is. No implementation or results yet. |

---

## 1. Problem

Developers sometimes commit credentials into source code: API keys, access
tokens, private keys, database passwords. This weakness is catalogued as
CWE-798 [mitre_cwe798]. Git keeps every revision, so a secret stays recoverable
from history even after it is deleted. Large-scale studies found leaked
secrets in more than 100,000 public repositories [meli2019howbad]. Almost a
third of surveyed developers had personally encountered such leaks
[krause2023pushed]. Automated scanners exist, but they are known to raise many
false positives [saha2020secrets; basak2023comparative], and teams need
evidence about what a dedicated tool adds over a simple script.

## 2. Research question and hypotheses

**RQ:** How effectively does Gitleaks detect synthetic secrets in Git
repositories compared with a custom regular-expression detector, in terms of
precision, recall, F1-score and scanning performance?

The sub-questions are:

- **RQ1:** overall effectiveness;
- **RQ2:** effectiveness per secret category;
- **RQ3:** false alarms per lookalike class;
- **RQ4:** secrets still at HEAD vs secrets that survive only in history;
- **RQ5:** scan time;
- **RQ6:** a pre-commit prevention control (secondary).

**H0:** Gitleaks does not demonstrate better overall detection effectiveness
than the regex baseline.
**H1:** Gitleaks demonstrates better overall detection effectiveness than the
regex baseline.

*Overall detection effectiveness* is measured by the F1-score on the held-out
test set. **H1 is considered supported** if Gitleaks has a higher pooled F1
**and** a higher F1 in at least 4 of the 5 test repositories. This is a
descriptive comparison, fixed before the test data exists.

## 3. Threat model (summary)

The threat is **accidental credential exposure** through Git history, later
exploited by:

- an opportunistic scanner of public code;
- a targeted attacker holding a repository copy;
- an insider with read access.

Assets are cloud, source-hosting, messaging and payment tokens, generic API
keys, private keys, database connection strings and passwords. In scope:
plaintext secrets in text files across the full commit history, and a
client-side pre-commit control. Out of scope: real credentials, third-party
repositories, credential validation, encoded or obfuscated secrets, and
non-Git surfaces. Full details: [threat_model.md](threat_model.md).

## 4. Method (summary)

1. **Synthetic benchmark.** A seeded (repeatable) Python generator builds
   small project-like Git repositories (about 50 commits each). It plants:
   - **fake secrets** in 8 categories: 5 with fixed formats (AWS-, GitHub-,
     Slack- and Stripe-style keys, private-key blocks) and 3 that depend on
     context (database connection strings, generic passwords, generic API
     keys);
   - **harmless lookalikes** in 5 classes: placeholders, values read from
     environment variables, hashes and UUIDs, documentation example keys, and
     dummy values in test files.

   Half of the secrets are deleted in a later commit, so they survive only in
   history. Ground truth is known by construction and stored with hashed
   values only.
2. **Detectors.**
   - **D1 = Gitleaks**: pinned version, default configuration, full-history
     `git` mode [gitleaks_repo].
   - **D2 = a custom regex baseline**: Python standard library only. It has
     one pattern per provider format (from public documentation), one
     private-key pattern, one connection-string pattern and one generic
     "keyword = value" pattern. No entropy and no allowlists.
   - Both scan the same repositories over the same scope (`git log -p --all`,
     added lines).
3. **Held-out evaluation.**
   - 2 development repositories for building the baseline, and 5 test
     repositories generated with different seeds.
   - The baseline and the scoring script are **frozen before** the test set
     is generated.
   - Gitleaks is never tuned.
4. **Metrics** (descriptive).
   - Precision, recall and F1.
   - False-positive rate on lookalikes.
   - Recall per category and per location.
   - Median scan time over 5 runs, plus one larger repository (about 1,000
     commits) for timing.
   - Raw counts are shown next to every percentage. Recall and FPR are
     reported because benchmark precision depends on the ratio of secrets to
     lookalikes [saito2015precision].
5. **Error analysis** of every false negative and false positive, by cause.
6. **Prevention.** A Gitleaks pre-commit hook, measured by block rate,
   false-block rate and added commit latency. Known limits: `--no-verify`
   bypass and per-clone installation [git_githooks].

Full design, fairness protocol and analysis plan:
[experimental_methodology.md](experimental_methodology.md). Related work:
[literature_review.md](literature_review.md).

## 5. Data source, authorization and ethics

- **All data is synthetic and generated by the team**, from seeds stored in
  the project.
- **No real credentials** are used, collected or validated.
- **No third-party or public repository** is scanned.
- **Safe handling.** Generated repositories contain synthetic tokens. They
  are kept local and never pushed to a hosted platform, to avoid triggering
  that platform's secret scanning. They are reproduced from seeds instead of
  being distributed. Scanner reports are kept as **redacted** evidence (no
  secret values) and are submitted.
- **Not used:** SecretBench [basak2023secretbench] is relevant but excluded,
  because it contains secrets mined from real public repositories.
- **Tools:** Gitleaks (MIT licence; version and binary checksum recorded in
  `docs/environment.md`) and the Python libraries listed in
  `requirements.txt`.
- **No human participants.**

## 6. Expected deliverables

- Generator, baseline, scorer and analysis code, with a README giving exact
  reproduction steps.
- Ground-truth files (hashes) and normalised results.
- Figures.
- A pre-commit workflow with tests.
- An English technical report of 8–12 pages.
- A 10-minute presentation.
- Contribution statement, AI-use declaration, data and authorization
  statement, and limitations.

## 7. Decisions requiring instructor approval

1. **Research question, hypotheses and decision rule.** F1 on the held-out
   test set; H1 supported if Gitleaks' pooled F1 is higher and it wins in at
   least 4 of 5 test repositories. We chose descriptive statistics on purpose,
   given the small synthetic benchmark.
2. **Scope and data source.** A synthetic, locally generated benchmark only.
   SecretBench is excluded (real secrets).
3. **Comparison set and breadth.** Gitleaks (default) vs a frozen regex
   baseline. The guide asks three-person groups for a broader evaluation. We
   propose meeting this through:
   - per-category, per-lookalike-class and location analyses;
   - timing on a larger repository;
   - a prevention-workflow evaluation.

   *Question:* is this sufficient, or do you expect an additional detector or
   configuration (e.g., a second scanner such as TruffleHog, or Gitleaks with
   a dev-tuned allowlist)?
4. **Benchmark parameters.** 7 repositories (2 development + 5 test), about
   50 commits each, 32 fake secrets and 25 lookalikes per repository: 114
   development cases and 285 evaluation cases.
5. **Packaging of the benchmark.** Distributing generator + seeds instead of
   raw repositories that contain synthetic token strings.
6. **Assessment clarification.** The rubric we received lists a criterion
   "methodology_ai_ranking" (15 points). Could you clarify what it assesses?

## 8. Main limitations (anticipated)

- **Synthetic data.** Results may not transfer to real repositories.
- **Format circularity.** For provider-formatted secrets, the generator and
  both detectors use the same public formats, so recall there is partly built
  in. These categories are reported separately.
- **Small benchmark.** 5 single-branch, template-based test repositories,
  about 20 secrets per category, so small differences are not meaningful.
- **One tool and version.** A single Gitleaks version in default
  configuration. Gitleaks is now in security-patch-only maintenance
  [gitleaks_repo].

## 9. AI assistance disclosure (this document)

These Phase 1 documents were drafted with Claude Opus 5.5 (Anthropic,
model ID `claude-opus-5-5`), accessed via claude.ai on 2026-12-11 and
simplified on 2026-12-12 at the team's request. The model
was also used to search the web and verify bibliographic metadata. The team
must review, correct and take responsibility for all content, and read the
cited papers before the final report. The team also used ChatGPT (OpenAI;
version to be recorded by the team) to plan the phases and review these
documents. A running log is kept in
[ai_usage_log.md](ai_usage_log.md).

## 10. Key references

See [references.bib](references.bib): 15 sources, of which 9 are
peer-reviewed.

# Experimental Methodology — Secret Detection in Source Repositories

**Project:** CYS5021 Term Project, Topic 07
**Document status:** Draft v0.3 (Phase 1 design, corrected during Phase 02). **Instructor approval: obtained** (confirmed by the student on 2026-12-12, D-024). **This document contains the design only; results of the final run are in `results/test/`.**
**Related:** [threat_model.md](threat_model.md), [literature_review.md](literature_review.md), [research_proposal.md](research_proposal.md)

Values marked **(proposed)** are fixed in this document before any test data
exists. They may change only **before** the test set is generated, and each
change is recorded in [decision_log.md](decision_log.md).

---

## 1. Research question and hypotheses

**RQ:** How effectively does Gitleaks detect synthetic secrets in Git
repositories compared with a custom regular-expression detector, in terms of
precision, recall, F1-score and scanning performance?

To answer it, we report:

| ID | What we look at | Measure |
|----|-----------------|---------|
| RQ1 | Overall effectiveness on the test repositories | Precision, recall, F1 (pooled over all test repositories) |
| RQ2 | Effectiveness per secret category | Recall per category |
| RQ3 | False alarms on harmless lookalikes | False-positive rate per lookalike class |
| RQ4 | Secrets still in the current files vs secrets only in history | Recall per location |
| RQ5 | Scanning performance | Median scan time |
| RQ6 (secondary) | Does a pre-commit hook stop secrets before they are committed? | Blocked / not blocked per test case; added commit time |

**Hypotheses:**

- **H0:** Gitleaks does not demonstrate better overall detection effectiveness
  than the regex baseline.
- **H1:** Gitleaks demonstrates better overall detection effectiveness than the
  regex baseline.

**How we decide (fixed in advance).** *Overall detection effectiveness* means
the F1-score on the test set. We consider **H1 supported** only if both
conditions hold:

1. Gitleaks has a higher pooled F1 than the baseline on the test set; **and**
2. Gitleaks has a higher F1 in **at least 4 of the 5** test repositories, so
   the result is consistent and not caused by one repository.

Otherwise we keep H0. We report all numbers in either case. This is a simple
descriptive comparison: the benchmark is small and synthetic, so we do not
claim statistical generalisation to real-world repositories.

## 2. Study design in one paragraph

Both detectors scan **exactly the same** synthetic Git repositories. Because
we created the repositories ourselves, we know where every fake secret and
every harmless lookalike is (the *ground truth*). We compare each detector's
findings with the ground truth, count correct and wrong findings, and compute
the metrics. The regex baseline is written using a separate set of
*development* repositories and frozen before the *test* repositories are
generated, so it cannot be tuned on the test data.

| Variable | Values |
|----------|--------|
| Detector (what we compare) | D1 = Gitleaks (pinned version, default settings); D2 = our regex baseline (frozen v1.0) |
| Breakdowns for analysis | Secret category; lookalike class; location (`head` / `history_only`) |
| Results measured | True positives, false positives, false negatives → metrics in Section 7; scan time |
| Kept the same for both | Repositories, Git history scanned, computer, software versions |

## 3. The two detectors and why we chose them

### 3.1 D1 — Gitleaks

- **Why:**
  - It is the tool named in the assignment.
  - It is open source, runs offline, and scans the full Git history
    (`git log -p`).
  - Its output is a documented JSON report with commit, file, line and rule
    [gitleaks_repo].
  - It performed well in a published comparison of secret-detection tools
    [basak2023comparative].
- **Settings:** default built-in rules, **no** custom allowlist. This is what a
  team gets out of the box, and it means Gitleaks is never tuned on our data.
- **Version and checksum:** pinned at **v8.30.1** (planned, the latest
  release found on 2026-12-12). We record the exact version (`gitleaks
  version`) **and** the SHA-256 checksum of the binary actually used, checked
  against the official `checksums.txt` of the release. See
  [environment.md](environment.md). Local verification done on 2026-12-12
  (version 8.30.1 and binary SHA-256 recorded; installed with WinGet, so the
  manual `checksums.txt` comparison was not performed, see D-023).
  Gitleaks' README says the tool is now feature-complete and only receives
  security fixes [gitleaks_repo], so a pinned version stays stable.
- **Planned command (to be checked against `gitleaks git --help` of the
  installed version):**
  `gitleaks git <repo> --log-opts="--all" --redact --report-format json --report-path <out.json> --no-banner`
  (the runner also passes `--exit-code 10` and an empty
  `--gitleaks-ignore-path`; neither changes what is detected, see D-028).
  `--redact` hides the secret values in the report; we only need the
  location (commit, file, line) to score a finding.
  Gitleaks exits with code 1 when it finds leaks; this is expected, not an
  error.

### 3.2 D2 — Our regex baseline

- **Why a baseline:** without a simple point of comparison, we cannot say
  whether Gitleaks is "good". Regular expressions are the basic technique
  behind secret scanners [meli2019howbad; sinha2015detecting; saha2020secrets].
  Comparing against them shows **what Gitleaks adds** on top of plain pattern
  matching (curated rules, keywords, entropy checks, allowlists).
- **How it works (kept simple):**
  1. A Python script that uses only the standard library (`re`, `subprocess`).
  2. It runs `git log -p --all` and reads the **added lines** of every commit,
     like Gitleaks does. It remembers the commit, the file and the line number.
  3. Rules:
     - one pattern per provider format (AWS, GitHub, Slack, Stripe), written
       from the providers' **public format documentation**, not copied from
       Gitleaks;
     - one pattern for private-key headers (`-----BEGIN … PRIVATE KEY-----`);
     - one pattern for connection strings with a password
       (`scheme://user:password@host`);
     - one generic pattern: a name containing a keyword (`password`,
       `passwd`, `pwd`, `secret`, `token`, `api_key`), followed by `=` or `:`
       and a value of at least 8 characters. The value may be **quoted** (any
       file) or **unquoted** (configuration files only: `.env`, `.env.*`,
       `.yaml`, `.yml`, `.ini`, `.cfg`, `.conf`, `.toml`, `.properties`).
       Unquoted values end at the first space or quote (D-026, D-030).
  4. **No** entropy check and **no** allowlist. It stays a pure regex detector.
- **Fairness rule:** the rules are written and tested **only** on the
  development repositories. They are then frozen with the Git tag
  `baseline-v1.0` **before** the test repositories are generated. After that,
  no rule is changed. If we later notice a weakness, we report it in the error
  analysis instead of fixing it.

## 4. The benchmark (synthetic test data)

### 4.1 How it is built

A Python generator creates small, project-like Git repositories from a
**seed** (a number that makes the "random" choices repeatable). Each
repository has ordinary code and configuration files and about **50 commits
(proposed)**. In some commits, the generator inserts:

- **positives:** simulated credential-related exposures. They are
  non-functional, credential-shaped fixtures that look real but work nowhere;
- **negatives:** harmless lookalikes that resemble secrets but are not.

Half of the fake secrets are **removed in a later commit**, so they exist only
in the history (`history_only`). The other half stay in the current files
(`head`). The generator writes the **ground-truth file** at the same time.

**The primary experiment always scans the full Git history.** It does not
scan the current files separately. `head` and `history_only` are labels
used afterwards to **split the results**; they are not two separate scans.

### 4.2 Secret categories (positives)

| ID | Category | Type |
|----|----------|------|
| P1 | Cloud access key ID (AWS-style) | Fixed format (known prefix + length). *Note:* an AWS access key ID alone is **not** a complete authentication secret (it must be paired with a secret access key). It is included because exposing it is a credential-related exposure that scanners flag, and it identifies the account |
| P2 | GitHub-style personal access token | Fixed format |
| P3 | Slack-style bot token | Fixed format |
| P4 | Stripe-style secret key | Fixed format |
| P5 | Private key block (PEM) | Fixed format (BEGIN/END lines) |
| P6 | Database connection string with password | Depends on context |
| P7 | Generic password in an assignment (human-like, e.g. word + digits) | Depends on context |
| P8 | Generic API key without vendor prefix (random string) | Depends on context |

- Exact formats are taken from public provider documentation and cited in the
  generator code (benchmark implementation phase).
- The private-key body is random base64. It *looks* like a key but is not a
  usable key.
- **Important for interpretation:** for fixed-format categories (P1–P5), the
  generator and both detectors use the same public formats, so both should
  find them easily. The real difference is expected on the **context-dependent**
  categories (P6–P8) and on the lookalikes. We therefore report P1–P5 and
  P6–P8 separately.

### 4.3 Lookalike classes (negatives)

| ID | Class | Example |
|----|-------|---------|
| N1 | Placeholders | `api_key = "<YOUR_API_KEY>"`, `password = "changeme"` |
| N2 | Reading from the environment (no value in code) | `password = os.environ["DB_PASSWORD"]` |
| N3 | Random-looking but harmless values | Commit hashes, SHA-256 checksums, UUIDs |
| N4 | Example keys from public documentation | Non-functional example values shown in vendor docs |
| N5 | Dummy values in test files | `password = "test"` in `tests/` |

**Labelling rule:** a positive is a simulated credential-related exposure, a
value that would be a credential or credential identifier (such as an AWS
access key ID) if the service were real. A negative is not a credential by
construction. The generator decides the label, not the detectors.

### 4.4 Size of the benchmark (proposed)

| Split | Repositories | Per repository | Purpose |
|-------|-------------|----------------|---------|
| `dev` (development) | 2 | 32 positives (4 per category), 25 negatives (5 per class) | Write and debug the baseline and the scoring script |
| `test` | 5 | same | Final evaluation, run **once** |

Each repository has 32 + 25 = 57 planted cases. The development set
therefore has **114 cases** (64 positives, 50 negatives). The evaluation
(test) set has **285 cases**: 160 positives (20 per category, 10 `head` + 10
`history_only`) and 125 negatives (25 per class). The dev and test
repositories use **different seeds**, so they contain different secrets,
different positions and different commit histories.

### 4.5 Ground-truth file

One row per planted item (CSV):

`item_id, repo_id, split, label (positive/negative), category, commit_sha, file_path, line_start, line_end, location (head/history_only), value_sha256`

We store only a **hash** of the fake value, not the value itself. This avoids
spreading token-like strings.

### 4.6 Avoiding "cheating" (held-out evaluation)

1. The baseline is developed only on the `dev` repositories.
2. The baseline **and** the scoring script are frozen (Git tag) **before** the
   `test` repositories are generated. The order is visible in the Git history.
3. Gitleaks is never tuned.
4. The test run is done once.
5. **Bug fix vs tuning: what is allowed after the freeze.**
   - **Allowed (harness bug fix):** correcting a *confirmed* error in our
     evaluation harness that makes the counts disagree with the definitions
     in this document. Examples: the scorer reads the wrong line number, the
     ground truth points to the wrong commit, a crash. If a rerun is needed,
     we **keep and disclose both** the original and the corrected results,
     with an explanation.
   - **Not allowed (tuning):** changing any baseline rule, any Gitleaks
     setting, or the matching rule because of what the test results show.
     Weaknesses found this way are reported in the error analysis.

## 5. Fair comparison

| What must be equal | How we ensure it |
|--------------------|------------------|
| Same data | Both detectors read the same repository folders (same commit IDs) |
| Same history scope | Both scan `git log -p --all`, i.e. all commits, added lines |
| Same scoring | One shared script converts both outputs to the same format and scores them the same way |
| Same machine | Same computer and session; runs one after the other, never in parallel |
| No unfair tuning | Baseline frozen before the test data exists; Gitleaks uses default settings |

## 6. Scoring (matching findings to the ground truth)

1. Both outputs are converted to one simple format:
   `detector, repo_id, commit_sha, file_path, line_start, line_end, rule_id`.
2. A finding **matches** a planted item if it has the **same commit**, the
   **same file** and an **overlapping line range**. The generator never puts
   two planted items on the same or adjacent lines, so a match is normally
   unambiguous.
3. **Each planted item is counted once.** Several findings on the same item
   still give one TP (positive) or one FP (lookalike).
4. **Unmatched findings are deduplicated.** Findings from the same detector
   with the same commit, file and overlapping lines count as **one** "other"
   FP.
5. **Ambiguous matches are flagged, not guessed.** A finding matches an item
   when its line range lies inside the item's range or contains it (a
   scanner may report only the BEGIN line of a private key). If one finding
   overlaps two planted items, or crosses the edge of an item (partly inside,
   partly outside), the scorer writes it to a review file (`results/review_ambiguous.csv`). Two team members decide
   together and record the decision. The generator design makes this rare.
6. Outcomes:

| Situation | Counted as |
|-----------|-----------|
| A fake secret is found (one or more findings) | 1 **TP** (extra findings on the same item are noted as duplicates, not as errors) |
| A fake secret is not found | 1 **FN** |
| A lookalike is reported | 1 **FP** (lookalike) |
| A lookalike is not reported | 1 **TN** (true negative) |
| A finding matches no planted item (e.g. on ordinary filler code) | 1 **FP** (other) — each one is inspected by hand |

## 7. Metrics

| Metric | Formula | Meaning |
|--------|---------|---------|
| Precision | TP / (TP + FP), where FP = lookalike FPs + "other" FPs | Of all alerts, how many are real secrets |
| Recall | TP / (TP + FN) | Of all fake secrets, how many were found |
| F1-score | 2TP / (2TP + FP + FN) | One number that balances precision and recall |
| False-positive rate (FPR) | FP on lookalikes / (FP on lookalikes + TN) = FP on lookalikes / number of lookalikes | How often harmless lookalikes trigger an alert |
| Recall per category | Recall computed for P1 … P8 separately | Which kinds of secrets each tool misses |
| Recall per location | Recall for `head` vs `history_only` | Whether deleted secrets are still found |
| Scan time | Median of the measured runs, in seconds | How fast each tool is |

- **Zero denominators.** If a detector reports nothing (TP + FP = 0),
  precision is **undefined** and shown as "n/a", never as 0 or 100%. F1 is
  computed from the counts, so it is 0 in that case if secrets were missed,
  and "n/a" only when TP = FP = FN = 0 (D-031). Recall and FPR always have non-zero denominators by design (every
  repository contains positives and lookalikes). The scoring code must handle
  these cases explicitly.
- **Pooled** means we add up TP, FP and FN over all 5 test repositories before
  computing the metric. We also show F1 for each repository, to check
  consistency (Section 1).
- **About precision:** our benchmark has roughly as many positives as
  negatives. Real projects have far fewer secrets, so real-world precision
  would usually be lower. We therefore also report recall and FPR, which do
  not depend on this ratio [saito2015precision].
- Results per category are based on 20 secrets each, so small differences
  (one or two secrets) should not be over-interpreted. We report the raw
  counts next to every percentage.

## 8. Measuring scan time

- Each detector scans each test repository **1 time as a warm-up (not
  counted) + 5 measured times (proposed)**. We report the median.
- The 5 timed runs only measure **speed**. The detectors are deterministic,
  so they are **not** 5 independent accuracy experiments. Accuracy is
  computed from one run.
- We also time both tools on **one larger repository** (about 1,000 commits,
  same generator). This shows how the time grows with history size. It is
  used for timing only.
- Time is measured from start to end of the command (Python
  `time.perf_counter()`).
- We record the computer and software used (CPU, RAM, operating system,
  Python, Git and Gitleaks versions) in `results/environment.json`.
- **Caveat:** Gitleaks is a compiled program (Go) and our baseline is a Python
  script. The comparison is between the tools as they are used, not between
  algorithms.
- **Sanity check:** we run each detector twice on one dev repository and check
  that both runs give the same findings.

## 9. Analysis plan

1. **Main results table:** TP, FP, FN, precision, recall, F1 and FPR for each
   detector (pooled over the test set).
2. **Per-repository F1 table:** 5 rows × 2 detectors, used for the H1 decision
   rule in Section 1.
3. **Charts (matplotlib):**
   - recall per category (grouped bars, one bar per detector);
   - FPR per lookalike class;
   - recall `head` vs `history_only`;
   - scan time.
4. **Error analysis (required):** we look at **every** false negative and false
   positive and assign a reason, for example:
   - format not covered by a rule;
   - no keyword nearby;
   - value too short or too "simple";
   - placeholder or example value reported;
   - multi-line key handled differently.

   For each reason we give a count and one example.
5. Tools: pandas for tables, matplotlib for charts.

## 10. Prevention workflow (RQ6, secondary)

- **Control:** a Git `pre-commit` hook that runs Gitleaks on the staged
  changes. If it finds a secret, the hook exits with an error and Git refuses
  the commit [git_githooks]. The exact command is checked against the pinned
  Gitleaks version in the prevention phase.
- **Tests:**
  1. a commit containing a fake secret, one per category → expected: blocked;
  2. a commit containing only a lookalike, one per class → we record whether
     it is (wrongly) blocked;
  3. a normal commit → expected: allowed;
  4. commit time with and without the hook (median of 5).
- **Known limitations (documented):**
  - a developer can skip the hook with `git commit --no-verify`;
  - hooks are not copied when a repository is cloned, so every developer has
    to install it [git_githooks].

## 11. Threats to validity

Grouped as in Wohlin et al. [wohlin2012experimentation].

| Type | Threat | What we do about it |
|------|--------|---------------------|
| Internal | Bugs in our generator or scoring script | Small pytest tests (same seed → same repository; ground truth points to the right lines; metric formulas on a hand-made example); manual check of a sample of matches |
| Internal | The baseline is unconsciously tuned to the test data | Baseline frozen before test data exists; different seeds |
| Construct | Fake secrets are not the same as real leaked secrets | Formats from public documentation; realistic file types; claims limited to our synthetic benchmark |
| Construct | Fixed-format secrets are easy for both tools by design | P1–P5 and P6–P8 reported separately |
| Construct | Benchmark precision depends on the ratio of secrets to lookalikes | Also report recall and FPR |
| External | Small, simple repositories; one Gitleaks version with default settings | Stated clearly; compared with published results on real data [basak2023comparative] |
| Conclusion | Only 5 test repositories, about 20 secrets per category | Raw counts reported; consistency rule for H1; no strong claims about small differences |
| Reproducibility | Different machines give different results | Fixed seeds; fixed Git author and dates (same commit IDs everywhere); pinned versions; one command per step |

## 12. Reproducibility

The submitted package will contain:

- the generator, baseline, scoring, analysis and hook scripts;
- `requirements.txt` with pinned versions, and the Gitleaks version and binary
  SHA-256 checksum;
- a config file with all seeds and parameters;
- the ground-truth files (hashes only);
- the result tables and charts;
- **redacted raw scanner evidence** (`results/raw_redacted/`): Gitleaks JSON
  reports produced with `--redact` and baseline reports that contain no
  secret values. They show exactly what each tool reported, without
  token-shaped strings. Before submission we check that they contain no
  secret values;
- `environment.json`;
- a README with the exact commands, for example
  `generate → scan → score → analyse`.

Generated repositories (and any unredacted scratch output) contain fake token
strings, so they are **not** pushed online and are excluded by `.gitignore`. Anyone can recreate them from the seeds, and a
test checks that the same seed always produces the same commit IDs.

## 13. Checklist before generating the test set

- [x] Instructor approval of RQ, hypotheses, scope, data source and plan
- [ ] "(proposed)" values confirmed (changes logged)
- [ ] Gitleaks version and binary SHA-256 checksum recorded
- [ ] Baseline frozen as `baseline-v1.0`
- [ ] Scoring script frozen; tests pass on the dev repositories

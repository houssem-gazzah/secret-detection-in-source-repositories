# Scanners and Scorer (Phase 04)

**Status:** built and checked on the **development** repositories only. The
baseline is **not frozen** (no `baseline-v1.0` tag) until the team has
reviewed it. No held-out test data exists.

## 1. How to run (Windows PowerShell, from the project root)

```powershell
.\.venv\Scripts\python.exe benchmark/generate_dataset.py --split dev   # only if not generated yet
.\.venv\Scripts\python.exe scanners/regex_scanner.py --split dev
.\.venv\Scripts\python.exe scanners/gitleaks_runner.py --split dev
.\.venv\Scripts\python.exe evaluation/score.py --split dev
.\.venv\Scripts\python.exe -m pytest -v
```

| Output | Content | Kept in Git? |
|---|---|---|
| `results/raw_local/dev/gitleaks_dev_0*.json` | Gitleaks' own report (`--redact`) | No |
| `results/raw_redacted/dev/findings_*.csv` | Sanitized findings: location and rule only | Yes |
| `results/dev/metrics.md`, `metrics.json` | Counts and metrics | Yes |
| `results/dev/errors.csv` | Every FN, lookalike FP and other FP | Yes |
| `results/dev/review_ambiguous.csv` | Findings needing a human decision (empty so far) | Yes |

### Freeze and held-out split

All commands accept `--split test`, but `generate_split()` refuses to create
test data until the Git tag `baseline-v1.0` exists and these files equal the
tagged versions (line endings ignored): the generator, `dataset_config.json`,
the three scanner files and `score.py`. Results go to separate folders
(`results/test/`, `results/raw_redacted/test/`) with their own report label.

PowerShell does not stop after a failed command, so check each step. If any
repository scan fails, that scanner writes no findings file and the scorer then
fails and leaves no metrics.

## 2. The pipeline

```
repository --> regex_scanner.py ----\
                                     >--> normalize.py --> findings CSV --> score.py <-- ground truth
repository --> gitleaks_runner.py --/
```

The scanners never read the ground truth. Only the scorer does.

## 3. Baseline rules (`scanners/regex_scanner.py`)

A **regular expression** is a text pattern. Each rule is tried on every line
that any commit added.

| Rule ID (`baseline-…`) | Finds | In words |
|---|---|---|
| `aws-access-key-id` | `AKIA…`, `ASIA…` | the prefix, then exactly 16 capitals or digits |
| `github-token` | `ghp_…`, `gho_…`, `ghu_…`, `ghs_…`, `ghr_…` | the prefix, then exactly 36 letters or digits |
| `slack-token` | `xoxb-…`, `xoxp-…` | prefix, a number of 10+ digits, `-`, 20+ characters |
| `stripe-secret-key` | `sk_live_…`, `sk_test_…`, `rk_…` | prefix, then 16+ letters or digits |
| `private-key-header` | `-----BEGIN … PRIVATE KEY-----` | only the first line of the block |
| `connection-string` | `scheme://user:password@host` | a URL that contains a user **and** a password |
| `generic-assignment` | `password = value` | a name containing `password`, `passwd`, `pwd`, `secret`, `token` or `api_key`, then `=` or `:`, then 8+ characters |

The generic rule has two forms (decision D-026):

- **quoted** value (`"…"` or `'…'`): in every file;
- **unquoted** value: only in configuration files (`.env`, `.env.*`, `.yaml`,
  `.yml`, `.ini`, `.cfg`, `.conf`, `.toml`, `.properties`; D-030).

The provider formats come from the providers' public descriptions (AWS IAM,
GitHub, Slack and Stripe documentation; PEM and URL syntax). The team should
check these pages and cite them in the report. No Gitleaks rule was copied.

There is **no allowlist** (list of values to ignore) and **no entropy check**
(a measure of how random a value looks). So it reports `changeme` too.

## 4. Important functions

**`scanners/regex_scanner.py`**

| Function | What it does |
|---|---|
| `matching_rules` | Returns the rules that match one line |
| `parse_patch` | Reads `git log -p` output and returns only added lines, with commit, file and line number. It counts the lines announced by each `@@` header, so file content is never mistaken for a header |
| `read_history` | Runs Git on the whole history |
| `scan_repository` | Applies the rules to every added line |

**`scanners/gitleaks_runner.py`**

| Function | What it does |
|---|---|
| `gitleaks_path` | Checks that version 8.30.1 is installed and has the needed options |
| `check_exit_code` | Tells apart "clean", "leaks found" and "the scan failed" |
| `scan_repository` | Runs Gitleaks on one repository and returns sanitized findings |

How the default configuration is protected: `GITLEAKS_*` and `GIT_*`
environment variables are removed; personal and system Git settings are
ignored; a repository containing `.gitleaks.toml` or `.gitleaksignore` is
refused; Gitleaks runs from an empty folder. `--exit-code 10` only changes the
number returned when leaks are found, because Gitleaks' default (1) is also
used for errors.

Both scanners read the same history: `git log -p -U0 --all`. Git shows no
patch for merge commits by default; the benchmark has none.

**`scanners/normalize.py`**: both tools report in different shapes. To score
them with the same code, each finding becomes seven columns: `detector,
repo_id, commit_sha, file_path, line_start, line_end, rule_id`.
`make_finding` rejects missing or impossible values; `from_gitleaks` copies
only five fields and drops the rest (including `Secret` and `Match`, which are
not trusted to be redacted).

**`evaluation/score.py`**

| Function | What it does |
|---|---|
| `match_findings` | Links each finding to a planted item (same repository, commit, file; one line range inside the other). Touching two items, or crossing an item's edge, is "ambiguous" |
| `merge_unmatched` | Findings on no item, on overlapping lines of the same commit and file, count as **one** false alarm, whatever the rule. Chains of overlaps merge; two different false alarms on one line count once |
| `metrics` | Computes the formulas below |
| `evaluate` | Scores one detector: pooled, per repository, per category, per location, list of errors |
| `report_text` | Writes the Markdown tables |

If any finding is ambiguous, no metrics are reported. The team records a
decision in a CSV (finding columns, `item_id` and `reason`) and runs
`score.py --split dev --decisions <file>`. A decision is accepted only for a
really ambiguous finding, naming an overlapped item or `other`, with a reason.

Safety: a scanner deletes its old findings file before scanning, the scorer
deletes its old results before scoring, detector and repository names are
checked, and error messages never repeat scanned text.

## 5. The metrics in plain words

| Count | Meaning |
|---|---|
| TP (true positive) | A planted secret that was found |
| FN (false negative) | A planted secret that was missed |
| FP lookalike | A harmless lookalike that was reported |
| TN (true negative) | A harmless lookalike that was left alone |
| FP other | An alert somewhere nothing was planted |

| Metric | Formula | Question it answers |
|---|---|---|
| Precision | TP / (TP + FP lookalike + FP other) | When it raises an alert, how often is it right? |
| Recall | TP / (TP + FN) | Of all secrets, how many did it find? |
| F1 | 2TP / (2TP + FP + FN) | One number balancing the two |
| Lookalike FPR | FP lookalike / (FP lookalike + TN) | How often does harmless text fool it? |

A metric with a zero denominator is "n/a". F1 comes from the counts, so it
is n/a only when TP = FP = FN = 0. Ordinary code lines are never counted as true
negatives.

## 6. Development results

See [`results/dev/metrics.md`](../results/dev/metrics.md).
**Development only: not evidence for the hypothesis.**

## 7. Limitations (read before freezing)

- **The baseline was written by the same AI that wrote the generator.** It
  knew the planted formats and variable names. Its 100% recall on the
  development data is therefore expected by construction and says little
  about real repositories. The test split uses the same templates, so this
  also applies to it.
- The unquoted-value restriction (D-026) was chosen knowing how the harmless
  `os.getenv(...)` lines look, before any scanner was run.
- The baseline reports only the BEGIN line of a private key and does not check
  that a key body follows.
- A secret split over several lines, or added only by a merge commit, is not
  found by the baseline.
- File names that Git must quote (rare special characters) stop the baseline
  with an error instead of being skipped.
- The benchmark limitations in
  [`dataset_documentation.md`](dataset_documentation.md) still apply (simple
  files, no GitHub checksum, repeated documentation examples).

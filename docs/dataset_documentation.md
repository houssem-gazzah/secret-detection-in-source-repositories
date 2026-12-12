# Synthetic Benchmark: Development Dataset (Phase 03)

Generator: [`benchmark/generate_dataset.py`](../benchmark/generate_dataset.py) ·
Settings: [`benchmark/dataset_config.json`](../benchmark/dataset_config.json) ·
Answer sheet: [`benchmark/ground_truth_dev.csv`](../benchmark/ground_truth_dev.csv) ·
Test evidence: [`results/dev_validation_summary.md`](../results/dev_validation_summary.md)

**All secrets in this benchmark are fake.** They are random characters in a
public format, never issued by any provider. The dataset was built
before any scanner existed (development results: see
[scanner_documentation.md](scanner_documentation.md)). **The held-out test
repositories have not been generated.**

## 1. The idea in plain words

A *secret* is a value that grants access: a password, an API key, a private
key. A *secret scanner* reads files and reports text that looks like one.
To measure a scanner we need an exam with a known answer sheet:

- the **exam** is a Git repository that we build;
- **positives** are fake secrets the scanner *should* report;
- **negatives** (lookalikes) are harmless text it *should not* report;
- the **ground truth** is the answer sheet: where each one is.

Git keeps old versions. If a secret is committed and the file is deleted
later, the current files no longer show it, but the history still does. That
is why half of the fake secrets are deleted in a later commit.

## 2. How to run it (Windows PowerShell, from the project root)

```powershell
.\.venv\Scripts\python.exe benchmark/generate_dataset.py --split dev
.\.venv\Scripts\python.exe -m pytest tests/test_dataset.py -v
```

If `benchmark/generated/dev_01` already exists, the script stops. To rebuild:

```powershell
.\.venv\Scripts\python.exe benchmark/generate_dataset.py --split dev --replace
```

`--replace` only deletes a folder that contains the marker file
`.git/cys5021_generated`, which the script writes itself.

## 3. Actual contents

| | dev_01 | dev_02 | Total |
|---|---|---|---|
| Seed | 101 | 102 | |
| Commits (branch `main`, no remote) | 50 | 50 | 100 |
| Commits that introduce a planted item | 35 | 35 | 70 |
| Files at HEAD | 54 | 54 | 108 |
| Positives | 32 | 32 | 64 |
| Negatives | 25 | 25 | 50 |
| Planted items | 57 | 57 | 114 |

Per category (both repositories together):

| Category | Items | At HEAD | History only |
|---|---|---|---|
| P1 … P8 (each) | 8 | 4 | 4 |
| N1 … N5 (each) | 10 | 10 | 0 |
| **All positives** | 64 | 32 | 32 |
| **All negatives** | 50 | 50 | 0 |

## 4. How each category is made

| ID | What it is | How the fake value is built |
|----|-----------|-----------------------------|
| P1 | AWS-style access key ID (not a complete secret on its own) | `AKIA` + 16 characters from A–Z and 2–7 |
| P2 | GitHub-style token | `ghp_` + 36 letters/digits (no real checksum) |
| P3 | Slack-style bot token | `xoxb-` 12 digits `-` 13 digits `-` 24 letters/digits |
| P4 | Stripe-style secret key | `sk_live_` + 24 letters/digits |
| P5 | PEM-shaped private key | BEGIN line, base64 of 1,190 random bytes in 64-character lines, END line. Not a usable key |
| P6 | Database connection string | `scheme://user:password@host:port/name`; scheme is PostgreSQL, MySQL, MongoDB or Redis; host ends in `.internal.example` (a reserved, fictional domain) |
| P7 | Human-like password | a word + 4 digits + one symbol |
| P8 | API key without vendor prefix | 32 random letters/digits |
| N1 | Placeholder | picked from a list (`changeme`, `<YOUR_API_KEY>`, …) |
| N2 | Value read from the environment | `os.environ[...]`, `os.getenv(...)`, `process.env.X` or `${X}` |
| N3 | Random-looking but harmless | 40- or 64-character hex hash, or a UUID |
| N4 | Public documentation example | 5 of 6 non-functional examples from AWS, GitHub and PostgreSQL documentation |
| N5 | Dummy value in a test file | `test`, `dummy`, `testpass`, … inside `tests/` |

**Where they are written.** Each item gets its own small file (`.py`, `.js`,
`.yaml`, `.env`, `.ini`, `.json`; private keys in `.pem`/`.key`), placed
between a few ordinary settings. Names are built from neutral words, such as
`config/billing_settings.ini`, so they do not reveal the label. Each file type
writes the value the usual way: quoted in Python, JavaScript and JSON,
unquoted in YAML, `.env` and INI.

## 5. How generation works

1. A **seed** starts Python's random number generator. The same seed gives
   the same "random" choices every time.
2. All 57 items are created first. For two of the four positives in each
   category, the item is marked "history only".
3. Each item is given a commit number in which it appears. History-only items
   also get a later commit number in which their file is **deleted**.
4. The script then makes 50 commits. Every commit contains one ordinary code
   change (a small helper function), plus any items due to appear or
   disappear. Commit messages describe only the ordinary change.
5. After each commit, the script asks Git for the commit ID (SHA) and notes it
   for the items added in that commit.
6. Finally it writes the ground-truth CSV, outside the repositories.

Files that hold planted items are never edited or moved afterwards, so each
secret appears as an added line exactly once in the history.

**Why the commit IDs are repeatable.** A commit ID is computed from the file
contents, message, author and date. The script fixes all of them: a fictional
author (`Benchmark Bot <bot@example.invalid>`), dates that start at a fixed
time, LF line endings, UTF-8, SHA-1 object format, no signing, no hooks, and
your personal Git configuration is ignored. Your global settings are not
changed.

## 6. The ground truth

One row per planted item:

| Column | Meaning |
|--------|---------|
| `item_id` | for example `dev_01-007` |
| `repo_id`, `split` | which repository; `dev` |
| `label` | `positive` or `negative` |
| `category` | P1–P8 or N1–N5 |
| `commit_sha` | the commit that **introduced** the item |
| `file_path` | path inside the repository, with `/` |
| `line_start`, `line_end` | line numbers in that commit, counting from 1 |
| `location` | `head` (still in the current files) or `history_only` |
| `value_sha256` | SHA-256 hash of the planted value |

**What is hashed:** exactly the value, encoded as UTF-8, without quotes or
variable name (token, password, URL, placeholder, or an expression such as
`os.getenv("API_KEY")`). For P5 it is the whole block from the BEGIN line to
the END line, joined with `\n`, with no final newline.

A **hash** is a one-way fingerprint: it lets us check that a value is correct
without writing the value in the answer sheet.

The labels come from the generator, never from a scanner.

## 7. The important Python functions

| Function | What it does |
|----------|--------------|
| `make_secret` | Builds one fake secret for a category P1–P8 |
| `make_lookalike_value` | Builds one harmless value for N1, N3 or N5 |
| `doc_examples` | Returns the public documentation examples for N4. The strings are split in the source so the project itself holds no token-shaped text |
| `assignment` | Writes "name = value" in the style of the file type |
| `wrap_in_file` | Surrounds that line with ordinary settings and reports its line number |
| `build_item` | Makes one planted item: file path, file content, line numbers, hash |
| `run_git` | Runs one Git command in a generated repository, with your personal Git settings switched off. It always names the repository explicitly, so it cannot touch the main project by accident |
| `init_repo` | Creates an empty repository and sets its local options |
| `write_file` | Writes UTF-8 text with LF line endings |
| `ordinary_change` | Adds a harmless helper function and returns the commit message |
| `generate_repository` | Builds one repository: plans the commits, makes them, returns the ground-truth rows |
| `remove_generated_repository` | Deletes a repository only if this script created it |
| `generate_split` | Builds all repositories of a split and writes the CSV |
| `main` | Reads the command line (`--split dev`, `--replace`) |

## 8. What the tests check

[`tests/test_dataset.py`](../tests/test_dataset.py) generates the dataset in a
temporary folder and compares the answer sheet with what Git really stored:
counts and distributions; that each commit exists; that the hash matches the
recorded lines; the format of each positive; that the lines were added by that
commit (read from the patch); presence or absence at HEAD; that each secret is
added only once; no label words in paths or messages; no plaintext in the CSV;
safe handling of existing folders; identical commit IDs on a second run; and
that the saved CSV and local repositories match a fresh generation.

## 9. Limitations

- **The repositories are very simple.** One planted item per small file, and
  plain filler code. Real projects are messier, so both scanners will probably
  raise fewer unexpected false alarms here than in practice.
- **Deletion removes the whole file.** Real developers often edit the line
  instead. Lookalikes are never deleted.
- **Fixed formats are shared knowledge.** P1–P5 follow public formats that
  detectors also use.
- **No checksums.** Real GitHub tokens end in a checksum; ours are random. A
  scanner that verified checksums would reject them.
- **N4 has only 6 examples**, so they repeat between repositories and will
  also repeat in the test split.
- **The code does not run.** For example, a Python file may use `os.environ`
  without `import os`.
- **Repeatability was checked on one computer only** (Windows, Python 3.12.3,
  Git 2.48.1). A different Python version might make different random choices.
- **Quoting (resolved, D-026).** Unquoted values are normal in YAML,
  `.env` and INI files. In the dev data 3 of 8 P7 and 6 of 8 P8 values are
  unquoted. The baseline's generic rule therefore accepts unquoted values
  in configuration files (decided before any scanner run).

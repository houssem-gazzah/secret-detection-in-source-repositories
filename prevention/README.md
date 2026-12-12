# Pre-commit hook (RQ6)

`pre-commit` runs Gitleaks 8.30.1, default rules, on the **staged** changes and
blocks the commit if it finds a possible secret or if anything goes wrong.

## Reproduce (Windows PowerShell, project root)

```powershell
.\.venv\Scripts\python.exe prevention/demo.py
.\.venv\Scripts\python.exe -m pytest tests/test_prevention.py -q
```

`demo.py` builds temporary synthetic repositories, installs the hook only there
(it refuses other folders), and makes real commit attempts.

## Results (`results/prevention/`)

| | Result |
|---|---|
| Secrets blocked | 6 of 8 (missed: P6 database connection string, P7 password) |
| Lookalikes falsely blocked | 0 of 5 |
| Clean commit blocked | no |
| Median `git commit` time, without / with hook | 0.09 s / 2.03 s (added 1.94 s) |

One fixture per category (seed 401), so these are single observations, not
rates for real projects. In the test run Gitleaks also reported 1 of 25
placeholders and 2 of 25 documentation examples, so false blocks can happen.
Latency was measured on one laptop, median of 5 runs after a warm-up.

## Limitations

- **Missed secrets:** anything Gitleaks does not detect is committed.
- **False blocks:** a harmless value can stop a commit.
- **Local bypass:** `git commit --no-verify`, deleting the hook, changing
  `core.hooksPath`, or a `gitleaks:allow` comment on the line.
- **Not distributed:** cloning a repository does not copy its hooks; every
  developer must install it.
- Only staged changes are checked. Existing history is not.
- A server-side or CI scan would still be needed; neither is built here.

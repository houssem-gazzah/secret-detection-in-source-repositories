# Phase 04.1 pre-freeze corrections (DEVELOPMENT ONLY)

Both scanners were rerun on the unchanged development data. Originals are in `original/`.
Findings files and `metrics.md` are identical before and after.

| Detector | TP | FP lookalike | FP other | FN | TN | Precision | Recall | F1 | FPR |
|---|---|---|---|---|---|---|---|---|---|
| baseline (before and after) | 64 | 31 | 0 | 0 | 19 | 67.4% | 100% | 80.5% | 62% |
| gitleaks (before and after) | 48 | 2 | 0 | 16 | 48 | 96.0% | 75% | 84.2% | 4% |

Full test suite (`python -m pytest -q`):

```
........................................................................ [ 75%]
.......................                                                  [100%]
95 passed in 94.20s (0:01:34)
```

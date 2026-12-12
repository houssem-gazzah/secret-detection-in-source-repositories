# DEVELOPMENT ONLY - not evidence for the research hypothesis

| Detector | TP | FP lookalike | FP other | FN | TN | Precision | Recall | F1 | Lookalike FPR |
|---|---|---|---|---|---|---|---|---|---|
| baseline | 64 | 31 | 0 | 0 | 19 | 67.4% | 100.0% | 80.5% | 62.0% |
| baseline, dev_01 | 32 | 15 | 0 | 0 | 10 | 68.1% | 100.0% | 81.0% | 60.0% |
| baseline, dev_02 | 32 | 16 | 0 | 0 | 9 | 66.7% | 100.0% | 80.0% | 64.0% |
| gitleaks | 48 | 2 | 0 | 16 | 48 | 96.0% | 75.0% | 84.2% | 4.0% |
| gitleaks, dev_01 | 24 | 1 | 0 | 8 | 24 | 96.0% | 75.0% | 84.2% | 4.0% |
| gitleaks, dev_02 | 24 | 1 | 0 | 8 | 24 | 96.0% | 75.0% | 84.2% | 4.0% |

## Recall per category

| | baseline | gitleaks |
|---|---|---|
| P1 | 8/8 | 8/8 |
| P2 | 8/8 | 8/8 |
| P3 | 8/8 | 8/8 |
| P4 | 8/8 | 8/8 |
| P5 | 8/8 | 8/8 |
| P6 | 8/8 | 0/8 |
| P7 | 8/8 | 0/8 |
| P8 | 8/8 | 8/8 |

## Lookalikes reported (FPR per class)

| | baseline | gitleaks |
|---|---|---|
| N1 | 10/10 | 0/10 |
| N2 | 4/10 | 0/10 |
| N3 | 0/10 | 0/10 |
| N4 | 10/10 | 2/10 |
| N5 | 7/10 | 0/10 |

## Recall per location

| | baseline | gitleaks |
|---|---|---|
| head | 32/32 | 24/32 |
| history_only | 32/32 | 24/32 |

# HELD-OUT TEST SET - final evaluation

| Detector | TP | FP lookalike | FP other | FN | TN | Precision | Recall | F1 | Lookalike FPR |
|---|---|---|---|---|---|---|---|---|---|
| baseline | 160 | 80 | 0 | 0 | 45 | 66.7% | 100.0% | 80.0% | 64.0% |
| baseline, test_01 | 32 | 17 | 0 | 0 | 8 | 65.3% | 100.0% | 79.0% | 68.0% |
| baseline, test_02 | 32 | 16 | 0 | 0 | 9 | 66.7% | 100.0% | 80.0% | 64.0% |
| baseline, test_03 | 32 | 16 | 0 | 0 | 9 | 66.7% | 100.0% | 80.0% | 64.0% |
| baseline, test_04 | 32 | 14 | 0 | 0 | 11 | 69.6% | 100.0% | 82.1% | 56.0% |
| baseline, test_05 | 32 | 17 | 0 | 0 | 8 | 65.3% | 100.0% | 79.0% | 68.0% |
| gitleaks | 121 | 3 | 0 | 39 | 122 | 97.6% | 75.6% | 85.2% | 2.4% |
| gitleaks, test_01 | 24 | 1 | 0 | 8 | 24 | 96.0% | 75.0% | 84.2% | 4.0% |
| gitleaks, test_02 | 25 | 1 | 0 | 7 | 24 | 96.2% | 78.1% | 86.2% | 4.0% |
| gitleaks, test_03 | 24 | 0 | 0 | 8 | 25 | 100.0% | 75.0% | 85.7% | 0.0% |
| gitleaks, test_04 | 24 | 0 | 0 | 8 | 25 | 100.0% | 75.0% | 85.7% | 0.0% |
| gitleaks, test_05 | 24 | 1 | 0 | 8 | 24 | 96.0% | 75.0% | 84.2% | 4.0% |

## Recall per category

| | baseline | gitleaks |
|---|---|---|
| P1 | 20/20 | 20/20 |
| P2 | 20/20 | 20/20 |
| P3 | 20/20 | 20/20 |
| P4 | 20/20 | 20/20 |
| P5 | 20/20 | 20/20 |
| P6 | 20/20 | 0/20 |
| P7 | 20/20 | 1/20 |
| P8 | 20/20 | 20/20 |

## Lookalikes reported (FPR per class)

| | baseline | gitleaks |
|---|---|---|
| N1 | 25/25 | 1/25 |
| N2 | 14/25 | 0/25 |
| N3 | 0/25 | 0/25 |
| N4 | 25/25 | 2/25 |
| N5 | 16/25 | 0/25 |

## Recall per location

| | baseline | gitleaks |
|---|---|---|
| head | 80/80 | 60/80 |
| history_only | 80/80 | 61/80 |

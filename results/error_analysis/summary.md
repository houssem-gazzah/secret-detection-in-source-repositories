# Error analysis of the held-out test run

All 122 errors (no "other" false positives). Details: `error_analysis.csv`.

| Detector | Error | Category | Count | Explanation | Certainty |
|---|---|---|---|---|---|
| baseline | FP_lookalike | N1 | 25 | placeholder of 8+ characters after a keyword name; the baseline has no allowlist | confirmed |
| baseline | FP_lookalike | N2 | 14 | unquoted ${VAR} reference in a configuration file, read as a value; the baseline has no allowlist | confirmed |
| baseline | FP_lookalike | N4 | 25 | public example has the same format as a real credential; the baseline has no allowlist | confirmed |
| baseline | FP_lookalike | N5 | 16 | dummy value of 8+ characters after a keyword name; the baseline has no allowlist | confirmed |
| gitleaks | FN | P6 | 20 | likely: variable name lacks the generic rule's keywords, and no default rule id is for database connection strings | likely |
| gitleaks | FN | P7 | 5 | human-like password is not random enough | rule-based evidence |
| gitleaks | FN | P7 | 14 | the pattern's value characters exclude ! # ? and need 10+ characters | rule-based evidence |
| gitleaks | FP_lookalike | N1 | 1 | placeholder is varied enough to pass the generic rule's entropy test | uncertain |
| gitleaks | FP_lookalike | N4 | 2 | public example has a real token format | likely |

## How far to trust this

- Gitleaks 222 default rules; its `generic-api-key` rule (entropy above 3.5) was read from the installed program.
- Predicting P7 detection from that rule alone agrees with the observed result for 20 of 20 passwords.
- Password explanations are rule-based evidence from one published rule, not a complete trace of Gitleaks' internal processing.
- The database-string explanation is likely, not confirmed: other rules were not examined one by one.
- Explanations were written by the AI and have not been reviewed by the team.

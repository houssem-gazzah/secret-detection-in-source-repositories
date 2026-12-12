# Phase 04: Validation Summary (DEVELOPMENT ONLY)

Date: 2026-12-12, team's Windows computer. Actual outputs (project folder path
replaced by `<project>`). Not yet reviewed by the team.

## Development run

```
$ python scanners/regex_scanner.py --split dev
dev_01: 60 findings
dev_02: 61 findings
Wrote results\raw_redacted\dev\findings_baseline.csv
$ python scanners/gitleaks_runner.py --split dev
dev_01: 25 findings
dev_02: 25 findings
Wrote results\raw_redacted\dev\findings_gitleaks.csv
$ python evaluation/score.py --split dev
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

exit 0
```

## Checks on the findings

- Private keys: Gitleaks reports lines 1-27, the baseline line 1; all 8 matched.
- Baseline: 121 findings = 95 items + 26 extra rule hits on the same items.
- Gitleaks: 50 findings = 48 TP + 2 lookalike FP; 50 commits scanned per repository.
- A second run of each scanner gave identical findings files.
- No scanner rule was changed after seeing these results. Gitleaks was not tuned.

## Tests (`.venv\Scripts\python.exe -m pytest -v`)

```
============================= test session starts =============================
platform win32 -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- <project>\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: <project>
configfile: pytest.ini
testpaths: tests
collecting ... collected 72 items

tests/test_dataset.py::test_total_and_per_repository_counts PASSED       [  1%]
tests/test_dataset.py::test_category_and_location_distribution PASSED    [  2%]
tests/test_dataset.py::test_each_repository_has_50_commits_and_no_remote PASSED [  4%]
tests/test_dataset.py::test_introducing_commits_exist PASSED             [  5%]
tests/test_dataset.py::test_hashes_match_the_recorded_lines PASSED       [  6%]
tests/test_dataset.py::test_positive_values_have_the_right_format PASSED [  8%]
tests/test_dataset.py::test_recorded_lines_were_added_by_the_recorded_commit PASSED [  9%]
tests/test_dataset.py::test_head_items_are_present_and_history_only_items_are_absent PASSED [ 11%]
tests/test_dataset.py::test_each_secret_is_added_exactly_once_in_history PASSED [ 12%]
tests/test_dataset.py::test_planted_items_are_far_apart PASSED           [ 13%]
tests/test_dataset.py::test_paths_and_messages_do_not_reveal_labels PASSED [ 15%]
tests/test_dataset.py::test_ground_truth_stores_no_plaintext_values PASSED [ 16%]
tests/test_dataset.py::test_existing_output_is_not_overwritten_without_replace PASSED [ 18%]
tests/test_dataset.py::test_replace_refuses_a_folder_it_did_not_create PASSED [ 19%]
tests/test_dataset.py::test_same_seed_gives_identical_labels_and_commits PASSED [ 20%]
tests/test_dataset.py::test_committed_ground_truth_matches_the_generator PASSED [ 22%]
tests/test_dataset.py::test_local_repositories_match_the_generator PASSED [ 23%]
tests/test_environment.py::test_python_version_is_3_11_or_newer PASSED   [ 25%]
tests/test_environment.py::test_required_package_imports_with_pinned_version[pandas] PASSED [ 26%]
tests/test_environment.py::test_required_package_imports_with_pinned_version[matplotlib] PASSED [ 27%]
tests/test_environment.py::test_required_package_imports_with_pinned_version[pytest] PASSED [ 29%]
tests/test_environment.py::test_matplotlib_can_save_a_figure_without_a_screen PASSED [ 30%]
tests/test_environment.py::test_git_is_installed PASSED                  [ 31%]
tests/test_environment.py::test_gitleaks_is_installed PASSED             [ 33%]
tests/test_environment.py::test_gitleaks_has_the_pinned_version PASSED   [ 34%]
tests/test_environment.py::test_gitleaks_supports_git_history_scanning_options PASSED [ 36%]
tests/test_evaluation.py::test_hand_calculated_example PASSED            [ 37%]
tests/test_evaluation.py::test_other_commit_or_file_does_not_match PASSED [ 38%]
tests/test_evaluation.py::test_overlapping_unmatched_findings_count_once PASSED [ 40%]
tests/test_evaluation.py::test_ambiguous_findings_block_the_metrics[bad0] PASSED [ 41%]
tests/test_evaluation.py::test_ambiguous_findings_block_the_metrics[bad1] PASSED [ 43%]
tests/test_evaluation.py::test_zero_denominators PASSED                  [ 44%]
tests/test_evaluation.py::test_unknown_repository_is_an_error PASSED     [ 45%]
tests/test_gitleaks_runner.py::test_clean_repository_is_not_an_error PASSED [ 47%]
tests/test_gitleaks_runner.py::test_repository_with_findings_is_not_an_error PASSED [ 48%]
tests/test_gitleaks_runner.py::test_environment_configuration_cannot_replace_the_defaults PASSED [ 50%]
tests/test_gitleaks_runner.py::test_override_files_in_the_target_are_refused[.gitleaks.toml] PASSED [ 51%]
tests/test_gitleaks_runner.py::test_override_files_in_the_target_are_refused[.gitleaksignore] PASSED [ 52%]
tests/test_gitleaks_runner.py::test_a_folder_that_is_not_a_repository_fails PASSED [ 54%]
tests/test_gitleaks_runner.py::test_exit_codes PASSED                    [ 55%]
tests/test_gitleaks_runner.py::test_sanitized_output_keeps_only_approved_fields PASSED [ 56%]
tests/test_gitleaks_runner.py::test_malformed_findings_are_rejected[change0] PASSED [ 58%]
tests/test_gitleaks_runner.py::test_malformed_findings_are_rejected[change1] PASSED [ 59%]
tests/test_gitleaks_runner.py::test_malformed_findings_are_rejected[change2] PASSED [ 61%]
tests/test_gitleaks_runner.py::test_malformed_findings_are_rejected[change3] PASSED [ 62%]
tests/test_gitleaks_runner.py::test_malformed_findings_are_rejected[change4] PASSED [ 63%]
tests/test_gitleaks_runner.py::test_malformed_findings_are_rejected[change5] PASSED [ 65%]
tests/test_gitleaks_runner.py::test_missing_report_field_is_rejected PASSED [ 66%]
tests/test_regex_scanner.py::test_each_positive_category_has_a_rule[P1] PASSED [ 68%]
tests/test_regex_scanner.py::test_each_positive_category_has_a_rule[P2] PASSED [ 69%]
tests/test_regex_scanner.py::test_each_positive_category_has_a_rule[P3] PASSED [ 70%]
tests/test_regex_scanner.py::test_each_positive_category_has_a_rule[P4] PASSED [ 72%]
tests/test_regex_scanner.py::test_each_positive_category_has_a_rule[P5] PASSED [ 73%]
tests/test_regex_scanner.py::test_each_positive_category_has_a_rule[P6] PASSED [ 75%]
tests/test_regex_scanner.py::test_each_positive_category_has_a_rule[P7] PASSED [ 76%]
tests/test_regex_scanner.py::test_each_positive_category_has_a_rule[P8] PASSED [ 77%]
tests/test_regex_scanner.py::test_quoted_and_unquoted_assignments[PASSWORD = "Harbor4821!"-src/a.py] PASSED [ 79%]
tests/test_regex_scanner.py::test_quoted_and_unquoted_assignments[const apiKey = 'abcdefgh1234';-src/a.js] PASSED [ 80%]
tests/test_regex_scanner.py::test_quoted_and_unquoted_assignments[  "client_secret": "abcdefgh1234",-config/a.json] PASSED [ 81%]
tests/test_regex_scanner.py::test_quoted_and_unquoted_assignments[DB_PASSWORD=Harbor4821?-config/a.env] PASSED [ 83%]
tests/test_regex_scanner.py::test_quoted_and_unquoted_assignments[access_token: abcdefgh1234-config/a.yaml] PASSED [ 84%]
tests/test_regex_scanner.py::test_quoted_and_unquoted_assignments[smtp_password = Harbor4821.-config/a.ini] PASSED [ 86%]
tests/test_regex_scanner.py::test_quoted_and_unquoted_assignments[api_key = "abcdefgh1234"-config/a.ini] PASSED [ 87%]
tests/test_regex_scanner.py::test_some_harmless_lines_are_not_reported[password = "test"-src/a.py] PASSED [ 88%]
tests/test_regex_scanner.py::test_some_harmless_lines_are_not_reported[password: short12-config/a.yaml] PASSED [ 90%]
tests/test_regex_scanner.py::test_some_harmless_lines_are_not_reported[PASSWORD = os.getenv("DB_PASSWORD")-src/a.py] PASSED [ 91%]
tests/test_regex_scanner.py::test_some_harmless_lines_are_not_reported[const token = process.env.TOKEN;-src/a.js] PASSED [ 93%]
tests/test_regex_scanner.py::test_some_harmless_lines_are_not_reported[timeout_seconds: 300000000-config/a.yaml] PASSED [ 94%]
tests/test_regex_scanner.py::test_some_harmless_lines_are_not_reported[build_commit = 0123456789abcdef0123456789abcdef01234567-config/a.ini] PASSED [ 95%]
tests/test_regex_scanner.py::test_known_false_alarms_are_accepted_behaviour PASSED [ 97%]
tests/test_regex_scanner.py::test_patch_parser_handles_hunks_and_ignores_metadata PASSED [ 98%]
tests/test_regex_scanner.py::test_history_scan_reports_the_introducing_commit_and_line PASSED [100%]

======================== 72 passed in 90.23s (0:01:30) ========================
```

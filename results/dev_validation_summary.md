# Development Dataset: Validation Summary

Date: 2026-12-12. Computer: the team's Windows 10 computer (see `docs/environment.md`).
Run by Claude Code. These are actual outputs (only the local project folder path is replaced by `<project>`); the team has not yet reviewed them.

## Generation

```
$ .venv/Scripts/python.exe benchmark/generate_dataset.py --split dev --replace
Wrote 114 ground-truth rows to <project>\benchmark\ground_truth_dev.csv
Positives: 64   Negatives: 50
Repositories are in <project>\benchmark\generated
```

## Repositories

```
dev_01: commits=50 HEAD=9e6678b60fe67fe5576f593b8df0010781d76588 remotes=''
dev_02: commits=50 HEAD=b9573b473efe6158f3d76a189c3f55908b4c3383 remotes=''
```

## All tests (`.venv\Scripts\python.exe -m pytest -v`)

```
============================= test session starts =============================
platform win32 -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- <project>\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: <project>
configfile: pytest.ini
testpaths: tests
collecting ... collected 26 items

tests/test_dataset.py::test_total_and_per_repository_counts PASSED       [  3%]
tests/test_dataset.py::test_category_and_location_distribution PASSED    [  7%]
tests/test_dataset.py::test_each_repository_has_50_commits_and_no_remote PASSED [ 11%]
tests/test_dataset.py::test_introducing_commits_exist PASSED             [ 15%]
tests/test_dataset.py::test_hashes_match_the_recorded_lines PASSED       [ 19%]
tests/test_dataset.py::test_positive_values_have_the_right_format PASSED [ 23%]
tests/test_dataset.py::test_recorded_lines_were_added_by_the_recorded_commit PASSED [ 26%]
tests/test_dataset.py::test_head_items_are_present_and_history_only_items_are_absent PASSED [ 30%]
tests/test_dataset.py::test_each_secret_is_added_exactly_once_in_history PASSED [ 34%]
tests/test_dataset.py::test_planted_items_are_far_apart PASSED           [ 38%]
tests/test_dataset.py::test_paths_and_messages_do_not_reveal_labels PASSED [ 42%]
tests/test_dataset.py::test_ground_truth_stores_no_plaintext_values PASSED [ 46%]
tests/test_dataset.py::test_existing_output_is_not_overwritten_without_replace PASSED [ 50%]
tests/test_dataset.py::test_replace_refuses_a_folder_it_did_not_create PASSED [ 53%]
tests/test_dataset.py::test_same_seed_gives_identical_labels_and_commits PASSED [ 57%]
tests/test_dataset.py::test_committed_ground_truth_matches_the_generator PASSED [ 61%]
tests/test_dataset.py::test_local_repositories_match_the_generator PASSED [ 65%]
tests/test_environment.py::test_python_version_is_3_11_or_newer PASSED   [ 69%]
tests/test_environment.py::test_required_package_imports_with_pinned_version[pandas] PASSED [ 73%]
tests/test_environment.py::test_required_package_imports_with_pinned_version[matplotlib] PASSED [ 76%]
tests/test_environment.py::test_required_package_imports_with_pinned_version[pytest] PASSED [ 80%]
tests/test_environment.py::test_matplotlib_can_save_a_figure_without_a_screen PASSED [ 84%]
tests/test_environment.py::test_git_is_installed PASSED                  [ 88%]
tests/test_environment.py::test_gitleaks_is_installed PASSED             [ 92%]
tests/test_environment.py::test_gitleaks_has_the_pinned_version PASSED   [ 96%]
tests/test_environment.py::test_gitleaks_supports_git_history_scanning_options PASSED [100%]

======================== 26 passed in 82.74s (0:01:22) ========================
```

## Errors found on the way

1. First full run: **24 passed, 2 failed**. The generator set
   `core.excludesFile=nul`; Git for Windows then refused `git status`
   (`fatal: cannot use nul as an exclude file`). Fixed by pointing the setting
   to a non-existent file inside `.git/`. No test was changed.
2. Found by reading sample files: filler numbers were quoted in `.py`/`.js`
   files (`PAGE_SIZE = "50"`). Fixed; dataset regenerated and all tests rerun
   (output above).

No secret scanner was run on the dataset.

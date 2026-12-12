"""Checks for the synthetic development dataset (Phase 03).

Run from the project root:

    .\\.venv\\Scripts\\python.exe -m pytest tests/test_dataset.py -v

The tests generate the dataset in a temporary folder and check the ground truth
against what Git actually stored. They do not run any secret scanner.
"""

import collections
import csv
import hashlib
import pathlib
import re
import subprocess
import sys

import pytest

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "benchmark"))

import generate_dataset as generator  # noqa: E402

REPOS = ["dev_01", "dev_02"]

# Public format of each positive category (to check the right thing was planted).
FORMATS = {
    "P1": r"AKIA[A-Z2-7]{16}",
    "P2": r"ghp_[A-Za-z0-9]{36}",
    "P3": r"xoxb-\d{12}-\d{13}-[A-Za-z0-9]{24}",
    "P4": r"sk_live_[A-Za-z0-9]{24}",
    "P5": r"-----BEGIN RSA PRIVATE KEY-----\n(?:[A-Za-z0-9+/=]+\n)+-----END RSA PRIVATE KEY-----",
    "P6": r"(?:postgresql|mysql|mongodb|redis)://[a-z]+:[A-Za-z0-9]+@[a-z.]+\.internal\.example:\d+/[a-z]+",
    "P7": r"[A-Z][a-z]+\d{4}[!#?.]",
    "P8": r"[A-Za-z0-9]{32}",
}


def git(repo, *args):
    """Run a read-only Git command in a generated repository."""
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                            text=True, encoding="utf-8", check=True)
    return result.stdout


def read_truth(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def recorded_lines(repo, row, revision):
    """The lines that the ground truth points to, at the given commit."""
    lines = git(repo, "show", f"{revision}:{row['file_path']}").split("\n")
    return lines[int(row["line_start"]) - 1:int(row["line_end"])]


def find_value(lines, wanted_hash):
    """Return the text on these lines whose hash is `wanted_hash`, or None.

    A multi-line block must match as a whole. For a single line we try every
    substring, so the test does not depend on how the generator wrote the line.
    """
    block = "\n".join(lines)
    if sha256(block) == wanted_hash:
        return block
    if len(lines) != 1:
        return None
    for start in range(len(block)):
        for end in range(start + 1, len(block) + 1):
            if sha256(block[start:end]) == wanted_hash:
                return block[start:end]
    return None


def added_lines(repo, commit, path):
    """Line numbers that `commit` added to `path`, read from the Git patch."""
    patch = git(repo, "show", "--unified=0", "--format=", commit, "--", path)
    numbers = set()
    for match in re.finditer(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", patch, re.MULTILINE):
        start, count = int(match.group(1)), int(match.group(2) or 1)
        numbers.update(range(start, start + count))
    return numbers


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    """Generate the dev split once in a temporary folder."""
    folder = tmp_path_factory.mktemp("dataset")
    truth_path = folder / "truth.csv"
    generator.generate_split("dev", folder / "repos", truth_path)
    rows = read_truth(truth_path)
    values = {}   # item_id -> the planted text, read back from Git
    for row in rows:
        lines = recorded_lines(folder / "repos" / row["repo_id"], row, row["commit_sha"])
        values[row["item_id"]] = find_value(lines, row["value_sha256"])
    return {"folder": folder / "repos", "rows": rows, "values": values}


# ---------------------------------------------------------------- counts

def test_total_and_per_repository_counts(dataset):
    rows = dataset["rows"]
    assert len(rows) == 114
    assert collections.Counter(r["repo_id"] for r in rows) == {"dev_01": 57, "dev_02": 57}
    assert collections.Counter(r["label"] for r in rows) == {"positive": 64, "negative": 50}
    assert len({r["item_id"] for r in rows}) == 114
    assert {r["split"] for r in rows} == {"dev"}
    assert list(rows[0]) == generator.COLUMNS


def test_category_and_location_distribution(dataset):
    counts = collections.Counter((r["repo_id"], r["category"], r["location"])
                                 for r in dataset["rows"])
    for repo_id in REPOS:
        for category in generator.POSITIVE_CATEGORIES:
            assert counts[(repo_id, category, "head")] == 2
            assert counts[(repo_id, category, "history_only")] == 2
        for category in generator.NEGATIVE_CATEGORIES:
            assert counts[(repo_id, category, "head")] == 5
            assert counts[(repo_id, category, "history_only")] == 0
    positives = [r for r in dataset["rows"] if r["label"] == "positive"]
    assert collections.Counter(r["location"] for r in positives) == {"head": 32, "history_only": 32}
    for row in dataset["rows"]:
        assert row["label"] == ("positive" if row["category"].startswith("P") else "negative")


# ---------------------------------------------------------------- Git content

def test_each_repository_has_50_commits_and_no_remote(dataset):
    for repo_id in REPOS:
        repo = dataset["folder"] / repo_id
        assert git(repo, "rev-list", "--count", "--all").strip() == "50"
        assert git(repo, "remote").strip() == ""
        assert git(repo, "status", "--porcelain").strip() == ""


def test_introducing_commits_exist(dataset):
    for row in dataset["rows"]:
        repo = dataset["folder"] / row["repo_id"]
        assert git(repo, "cat-file", "-t", row["commit_sha"]).strip() == "commit"


def test_hashes_match_the_recorded_lines(dataset):
    missing = [r["item_id"] for r in dataset["rows"] if dataset["values"][r["item_id"]] is None]
    assert missing == []


def test_positive_values_have_the_right_format(dataset):
    for row in dataset["rows"]:
        if row["label"] == "positive":
            value = dataset["values"][row["item_id"]]
            assert re.fullmatch(FORMATS[row["category"]], value), row["item_id"]


def test_recorded_lines_were_added_by_the_recorded_commit(dataset):
    for row in dataset["rows"]:
        repo = dataset["folder"] / row["repo_id"]
        wanted = set(range(int(row["line_start"]), int(row["line_end"]) + 1))
        assert wanted <= added_lines(repo, row["commit_sha"], row["file_path"]), row["item_id"]


def test_head_items_are_present_and_history_only_items_are_absent(dataset):
    for repo_id in REPOS:
        repo = dataset["folder"] / repo_id
        head_files = set(git(repo, "ls-tree", "-r", "--name-only", "HEAD").splitlines())
        head_text = "".join(git(repo, "show", f"HEAD:{path}") for path in head_files)
        for row in (r for r in dataset["rows"] if r["repo_id"] == repo_id):
            value = dataset["values"][row["item_id"]]
            if row["location"] == "head":
                assert row["file_path"] in head_files
                assert find_value(recorded_lines(repo, row, "HEAD"), row["value_sha256"]) == value
            else:
                assert row["file_path"] not in head_files
                assert value not in head_text, row["item_id"]


def test_each_secret_is_added_exactly_once_in_history(dataset):
    """No planted secret is moved, copied or re-introduced by a later commit."""
    for repo_id in REPOS:
        repo = dataset["folder"] / repo_id
        patches = git(repo, "log", "--all", "--patch", "--format=")
        added = "\n".join(l[1:] for l in patches.split("\n")
                          if l.startswith("+") and not l.startswith("+++"))
        for row in (r for r in dataset["rows"]
                    if r["repo_id"] == repo_id and r["label"] == "positive"):
            assert added.count(dataset["values"][row["item_id"]]) == 1, row["item_id"]


def test_planted_items_are_far_apart(dataset):
    """Every item has its own file, so two items can never share or touch lines."""
    places = [(r["repo_id"], r["file_path"]) for r in dataset["rows"]]
    assert len(places) == len(set(places))


# ---------------------------------------------------------------- safety

def test_paths_and_messages_do_not_reveal_labels(dataset):
    words = r"(?i)secret|password|token|fake|dummy|positive|negative|lookalike|\bP[1-8]\b|\bN[1-5]\b"
    for row in dataset["rows"]:
        assert not re.search(words, row["file_path"]), row["file_path"]
        assert "\\" not in row["file_path"] and not row["file_path"].startswith("/")
    for repo_id in REPOS:
        messages = git(dataset["folder"] / repo_id, "log", "--all", "--format=%B")
        assert not re.search(words, messages)


def test_ground_truth_stores_no_plaintext_values(dataset):
    text = "\n".join(",".join(row.values()) for row in dataset["rows"])
    for row in dataset["rows"]:
        value = dataset["values"][row["item_id"]]
        if row["label"] == "positive":
            assert value not in text


def test_existing_output_is_not_overwritten_without_replace(dataset, tmp_path):
    with pytest.raises(SystemExit, match="already exists"):
        generator.generate_split("dev", dataset["folder"], tmp_path / "truth.csv")


def test_replace_refuses_a_folder_it_did_not_create(tmp_path):
    foreign = tmp_path / "dev_01"
    foreign.mkdir()
    (foreign / "keep.txt").write_text("important", encoding="utf-8")
    with pytest.raises(SystemExit, match="Refusing"):
        generator.generate_split("dev", tmp_path, tmp_path / "truth.csv", replace=True)
    assert (foreign / "keep.txt").read_text(encoding="utf-8") == "important"


# ---------------------------------------------------------------- reproducibility

def test_same_seed_gives_identical_labels_and_commits(dataset, tmp_path):
    generator.generate_split("dev", tmp_path / "repos", tmp_path / "truth.csv")
    assert read_truth(tmp_path / "truth.csv") == dataset["rows"]
    for repo_id in REPOS:
        # Equal commit IDs mean equal file contents, messages, authors and dates.
        first = git(dataset["folder"] / repo_id, "log", "--all", "--format=%H %T")
        second = git(tmp_path / "repos" / repo_id, "log", "--all", "--format=%H %T")
        assert first == second


def test_committed_ground_truth_matches_the_generator(dataset):
    saved = PROJECT_ROOT / "benchmark" / "ground_truth_dev.csv"
    if not saved.exists():
        pytest.skip("Run: python benchmark/generate_dataset.py --split dev")
    assert read_truth(saved) == dataset["rows"]


def test_local_repositories_match_the_generator(dataset):
    local = PROJECT_ROOT / "benchmark" / "generated"
    if not all((local / repo_id).is_dir() for repo_id in REPOS):
        pytest.skip("Run: python benchmark/generate_dataset.py --split dev")
    for repo_id in REPOS:
        assert (git(local / repo_id, "rev-parse", "HEAD")
                == git(dataset["folder"] / repo_id, "rev-parse", "HEAD"))
        assert git(local / repo_id, "status", "--porcelain").strip() == ""
        assert git(local / repo_id, "remote").strip() == ""

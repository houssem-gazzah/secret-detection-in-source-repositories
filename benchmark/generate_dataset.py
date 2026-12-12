"""Generate the synthetic Git repositories and their ground truth (Phase 03).

Every "secret" made here is FAKE: random characters in a public format. None of
them was ever issued by a provider and none of them gives access to anything.

Run from the project root (Windows PowerShell):

    .\\.venv\\Scripts\\python.exe benchmark/generate_dataset.py --split dev
"""

import argparse
import base64
import csv
import hashlib
import json
import os
import pathlib
import random
import shutil
import stat
import string
import subprocess

BENCHMARK_DIR = pathlib.Path(__file__).resolve().parent
CONFIG_PATH = BENCHMARK_DIR / "dataset_config.json"
PROJECT_ROOT = BENCHMARK_DIR.parent

# Held-out data may only be made once these files are frozen under this Git tag.
FREEZE_TAG = "baseline-v1.0"
FROZEN_FILES = ["benchmark/generate_dataset.py", "benchmark/dataset_config.json",
                "scanners/regex_scanner.py", "scanners/gitleaks_runner.py",
                "scanners/normalize.py", "evaluation/score.py"]

# A file with this name inside .git/ proves that this script created the folder.
MARKER = "cys5021_generated"

COLUMNS = ["item_id", "repo_id", "split", "label", "category", "commit_sha",
           "file_path", "line_start", "line_end", "location", "value_sha256"]

POSITIVE_CATEGORIES = ["P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8"]
NEGATIVE_CATEGORIES = ["N1", "N2", "N3", "N4", "N5"]

LETTERS_DIGITS = string.ascii_letters + string.digits
BASE32 = string.ascii_uppercase + "234567"

COMPONENTS = ["auth", "billing", "search", "mailer", "reports", "storage",
              "queue", "catalog", "metrics", "export", "gateway", "scheduler"]
FILE_WORDS = ["settings", "client", "options", "service",
              "defaults", "worker", "setup", "runtime"]
FILE_TYPES = ["py", "js", "yaml", "env", "ini", "json"]

# Variable names used for each category (written in lower case here).
KEY_NAMES = {
    "P1": ["aws_access_key_id", "access_key_id"],
    "P2": ["github_token", "gh_token"],
    "P3": ["slack_bot_token", "slack_token"],
    "P4": ["stripe_secret_key", "stripe_api_key"],
    "P6": ["database_url", "db_url", "connection_string"],
    "P7": ["password", "db_password", "admin_password", "smtp_password"],
    "P8": ["api_key", "apikey", "access_token", "client_secret"],
    "N1": ["api_key", "password", "secret_key", "access_token", "db_password"],
    "N2": ["api_key", "password", "secret_key", "access_token", "db_password"],
    "N3": ["build_commit", "checksum_sha256", "request_id", "release_hash"],
    "N5": ["password", "api_key", "token", "secret"],
}

PLACEHOLDERS = ["<YOUR_API_KEY>", "changeme", "REPLACE_ME", "your-password-here",
                "xxxxxxxxxxxxxxxx", "<db-password>", "TODO-set-before-deploy",
                "insert-token-here"]

DUMMY_VALUES = ["test", "dummy", "password123", "fake-token", "not-a-real-key",
                "dummy-secret", "testpass", "example"]


def doc_examples():
    """Example values printed in public vendor documentation (non-functional).

    They are split with '+' so this source file holds no token-shaped string.
    """
    return [
        ("aws_access_key_id", "AKIA" + "IOSFODNN7EXAMPLE"),                # AWS IAM docs
        ("aws_access_key_id", "AKIA" + "I44QH8DHBEXAMPLE"),                # AWS IAM docs
        ("aws_secret_access_key", "wJalrXUtnFEMI/K7MDENG/" + "bPxRfiCYEXAMPLEKEY"),
        ("aws_secret_access_key", "je7MtGbClwBF/2Zp9Utk/" + "h3yCo8nvbEXAMPLEKEY"),
        ("github_token", "gho_" + "16C7e42F292c6912E7710c838347Ae178B4a"),  # GitHub OAuth docs
        ("database_url", "postgresql://" + "user:secret@localhost"),       # PostgreSQL libpq docs
    ]


# ------------------------------------------------------------ fake values

def random_text(rng, alphabet, length):
    """Return `length` random characters taken from `alphabet`."""
    return "".join(rng.choice(alphabet) for _ in range(length))


def make_secret(category, rng):
    """Return one fake secret (a positive) for category P1 ... P8."""
    if category == "P1":   # AWS-style access key ID: AKIA + 16 characters
        return "AKIA" + random_text(rng, BASE32, 16)
    if category == "P2":   # GitHub-style personal access token
        return "ghp_" + random_text(rng, LETTERS_DIGITS, 36)
    if category == "P3":   # Slack-style bot token
        return "-".join(["xoxb",
                         random_text(rng, string.digits, 12),
                         random_text(rng, string.digits, 13),
                         random_text(rng, LETTERS_DIGITS, 24)])
    if category == "P4":   # Stripe-style secret key
        return "sk_live_" + random_text(rng, LETTERS_DIGITS, 24)
    if category == "P5":   # PEM-shaped block with random bytes (not a real key)
        body = base64.b64encode(rng.randbytes(1190)).decode("ascii")
        lines = [body[i:i + 64] for i in range(0, len(body), 64)]
        kind = "RSA " + "PRIVATE KEY"
        return "\n".join([f"-----BEGIN {kind}-----", *lines, f"-----END {kind}-----"])
    if category == "P6":   # connection string with a password, fictional host
        scheme, port = rng.choice([("postgresql", 5432), ("mysql", 3306),
                                   ("mongodb", 27017), ("redis", 6379)])
        user = rng.choice(["app", "service", "reporting", "admin"])
        password = random_text(rng, LETTERS_DIGITS, rng.randint(10, 16))
        host = rng.choice(["db", "data", "store"]) + ".shop.internal.example"
        name = rng.choice(["orders", "inventory", "accounts"])
        return f"{scheme}://{user}:{password}@{host}:{port}/{name}"
    if category == "P7":   # human-like password: word + digits + symbol
        word = rng.choice(["Harbor", "Maple", "Falcon", "Copper", "Willow",
                           "Granite", "Meadow", "Lantern", "Summit", "Pepper"])
        return word + random_text(rng, string.digits, 4) + rng.choice(["!", "#", "?", "."])
    if category == "P8":   # random API key without a vendor prefix
        return random_text(rng, LETTERS_DIGITS, 32)
    raise ValueError(f"Unknown category: {category}")


def make_lookalike_value(category, rng):
    """Return one harmless value for categories N1, N3 or N5."""
    if category == "N1":
        return rng.choice(PLACEHOLDERS)
    if category == "N5":
        return rng.choice(DUMMY_VALUES)
    kind = rng.choice(["commit", "sha256", "uuid"])
    if kind == "commit":
        return random_text(rng, "0123456789abcdef", 40)
    if kind == "sha256":
        return random_text(rng, "0123456789abcdef", 64)
    parts = [random_text(rng, "0123456789abcdef", n) for n in (8, 4, 4, 4, 12)]
    return "-".join(parts)


# ------------------------------------------------------------ file contents

def assignment(file_type, name, value, is_code=False):
    """Write 'name = value' the way this file type normally writes it.

    is_code=True means `value` is an expression (not a string), so no quotes.
    """
    if file_type == "py":
        return f"{name.upper()} = {value}" if is_code else f'{name.upper()} = "{value}"'
    if file_type == "js":
        words = name.split("_")
        camel = words[0] + "".join(w.capitalize() for w in words[1:])
        return f"const {camel} = {value};" if is_code else f'const {camel} = "{value}";'
    if file_type == "yaml":
        return f"{name}: {value}"
    if file_type == "env":
        return f"{name.upper()}={value}"
    if file_type == "ini":
        return f"{name} = {value}"
    if file_type == "json":
        return f'  "{name}": "{value}",'
    raise ValueError(f"Unknown file type: {file_type}")


def wrap_in_file(file_type, line, rng):
    """Put one line between ordinary settings.

    Returns (file text, line number of `line`), counting from 1.
    """
    fillers = [("timeout_seconds", "30"), ("max_retries", "5"), ("page_size", "50"),
               ("log_level", "info"), ("region", "eu-central"), ("pool_size", "10")]
    rng.shuffle(fillers)
    before = rng.randint(1, 4)
    after = rng.randint(1, 2)

    top = [assignment(file_type, n, v, v.isdigit()) for n, v in fillers[:before]]
    bottom = [assignment(file_type, n, v, v.isdigit()) for n, v in fillers[before:before + after]]
    if file_type == "json":
        lines = ["{", *top, line, *bottom, '  "enabled": true', "}"]
        number = 2 + before
    else:
        header = {"py": '"""Component configuration."""', "js": "// Component configuration",
                  "yaml": "# Component configuration", "env": "# Component configuration",
                  "ini": "[component]"}[file_type]
        lines = [header, "", *top, line, *bottom]
        number = 3 + before
    return "\n".join(lines) + "\n", number


def build_item(category, names, examples, rng):
    """Create one planted item: its file, its line numbers and its hash.

    `names` is a list of unused (component, word) pairs for file names.
    `examples` is a list of unused documentation examples (used by N4).
    """
    component, word = names.pop()
    item = {"category": category,
            "label": "positive" if category.startswith("P") else "negative"}

    if category == "P5":
        value = make_secret(category, rng)
        folder, extension = rng.choice([("deploy", "pem"), ("config", "key")])
        item.update(path=f"{folder}/{component}_{word}.{extension}",
                    content=value + "\n", line_start=1,
                    line_end=len(value.splitlines()))
    else:
        file_type = rng.choice(FILE_TYPES)
        is_code = False
        if category == "N2":   # the value is read from the environment
            file_type = rng.choice(["py", "js", "yaml", "env", "ini"])
            name = rng.choice(KEY_NAMES[category])
            variable = name.upper()
            if file_type == "py":
                value = rng.choice([f'os.environ["{variable}"]', f'os.getenv("{variable}")'])
                is_code = True
            elif file_type == "js":
                value = f"process.env.{variable}"
                is_code = True
            else:
                value = "${" + variable + "}"
        elif category == "N4":
            name, value = examples.pop()
        else:
            if category == "N5":
                file_type = "py"   # dummy values live in test files
            name = rng.choice(KEY_NAMES[category])
            value = (make_secret(category, rng) if category.startswith("P")
                     else make_lookalike_value(category, rng))

        content, line_number = wrap_in_file(file_type, assignment(file_type, name, value, is_code), rng)
        if category == "N5":
            path = f"tests/test_{component}_{word}.py"
        else:
            folder = "src" if file_type in ("py", "js") else "config"
            path = f"{folder}/{component}_{word}.{file_type}"
        item.update(path=path, content=content,
                    line_start=line_number, line_end=line_number)

    # What is hashed: exactly the value (token, password, URL, expression ...),
    # without quotes or variable name. For P5: the whole block, from the BEGIN
    # line to the END line, joined with "\n", without a final newline.
    item["value_sha256"] = hashlib.sha256(value.encode("utf-8")).hexdigest()
    return item


# ------------------------------------------------------------ Git

def run_git(repo, *args, timestamp=None, config=None):
    """Run one Git command inside `repo`, ignoring the user's own Git settings."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    if timestamp is not None:
        for role in ("AUTHOR", "COMMITTER"):
            env[f"GIT_{role}_NAME"] = config["git_author_name"]
            env[f"GIT_{role}_EMAIL"] = config["git_author_email"]
            env[f"GIT_{role}_DATE"] = f"{timestamp} +0000"
    # --git-dir/--work-tree: never fall back to the main project repository.
    command = ["git", f"--git-dir={repo / '.git'}", f"--work-tree={repo}", *args]
    result = subprocess.run(command, cwd=repo, env=env, capture_output=True,
                            text=True, encoding="utf-8", check=True)
    return result.stdout.strip()


def init_repo(repo):
    """Create an empty repository with settings that make commits repeatable."""
    repo.mkdir(parents=True)
    run_git(repo, "init", "--quiet", "--object-format=sha1",
            "--initial-branch=main", "--template=")
    (repo / ".git" / MARKER).write_text("made by generate_dataset.py\n", encoding="utf-8")
    for key, value in [("core.autocrlf", "false"), ("core.eol", "lf"),
                       ("core.safecrlf", "false"), ("commit.gpgsign", "false"),
                       ("core.hooksPath", ".git/no-hooks"),
                       ("core.excludesFile", ".git/no-excludes"),
                       ("core.attributesFile", ".git/no-attributes")]:
        run_git(repo, "config", key, value)


def write_file(repo, path, text, append=False):
    """Write UTF-8 text with LF line endings."""
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "ab" if append else "wb") as handle:
        handle.write(text.encode("utf-8"))


def ordinary_change(repo, number, rng):
    """Make a normal, harmless code change and return the commit message."""
    component = rng.choice(COMPONENTS)
    verb = rng.choice(["format", "count", "filter", "sort", "load", "check"])
    function = f"{verb}_{component}_{number}"
    write_file(repo, f"src/{component}.py",
               f"\ndef {function}(items):\n"
               f'    """Helper for the {component} component."""\n'
               f"    return len(items) + {rng.randint(1, 99)}\n", append=True)
    return f"Add {verb} helper to {component}"


# ------------------------------------------------------------ one repository

def generate_repository(repo, repo_id, seed, split, config):
    """Create one repository and return its ground-truth rows."""
    rng = random.Random(seed)
    total_commits = config["commits_per_repository"]

    names = [(c, w) for c in COMPONENTS for w in FILE_WORDS]
    rng.shuffle(names)

    # Each repository shows every documentation example at most once.
    examples = rng.sample(doc_examples(), config["negatives_per_category"])

    items = []
    for category in POSITIVE_CATEGORIES:
        for number in range(config["positives_per_category"]):
            item = build_item(category, names, examples, rng)
            item["history_only"] = number < config["history_only_per_positive_category"]
            items.append(item)
    for category in NEGATIVE_CATEGORIES:
        for _ in range(config["negatives_per_category"]):
            item = build_item(category, names, examples, rng)
            item["history_only"] = False
            items.append(item)

    # Decide in which commit each item appears and, for history-only, disappears.
    for item in items:
        item["added_in"] = rng.randint(2, total_commits - 1)
        item["removed_in"] = (rng.randint(item["added_in"] + 1, total_commits)
                              if item["history_only"] else None)

    init_repo(repo)
    write_file(repo, "README.md", f"# Shop services ({repo_id})\n\nFictional demo application.\n")
    timestamp = config["first_commit_timestamp"]

    for number in range(1, total_commits + 1):
        message = ordinary_change(repo, number, rng)
        if number == 1:
            message = "Initial project layout"
        added = [i for i in items if i["added_in"] == number]
        for item in added:
            write_file(repo, item["path"], item["content"])
        for item in items:
            if item["removed_in"] == number:
                (repo / item["path"]).unlink()   # the value now exists only in history

        timestamp += rng.randint(600, 36000)
        run_git(repo, "add", "--all", "--force")
        run_git(repo, "commit", "--quiet", "-m", message, timestamp=timestamp, config=config)
        sha = run_git(repo, "rev-parse", "HEAD")
        for item in added:
            item["commit_sha"] = sha

    items.sort(key=lambda i: (i["added_in"], i["path"]))
    return [{"item_id": f"{repo_id}-{index:03d}", "repo_id": repo_id, "split": split,
             "label": i["label"], "category": i["category"], "commit_sha": i["commit_sha"],
             "file_path": i["path"], "line_start": i["line_start"], "line_end": i["line_end"],
             "location": "history_only" if i["history_only"] else "head",
             "value_sha256": i["value_sha256"]}
            for index, i in enumerate(items, start=1)]


# ------------------------------------------------------------ freeze gate

def require_freeze():
    """Stop unless every frozen file equals its version in the freeze tag.

    Line endings are ignored, because Git on Windows may write CRLF.
    """
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env["GIT_NO_REPLACE_OBJECTS"] = "1"
    changed = []
    for name in FROZEN_FILES:
        tagged = subprocess.run(
            ["git", "-C", str(PROJECT_ROOT), "cat-file", "blob", f"refs/tags/{FREEZE_TAG}:{name}"],
            capture_output=True, env=env)
        current = PROJECT_ROOT / name
        if (tagged.returncode != 0 or not current.is_file()
                or current.read_bytes().replace(b"\r\n", b"\n")
                != tagged.stdout.replace(b"\r\n", b"\n")):
            changed.append(name)
    if changed:
        raise SystemExit(f"Held-out data is blocked: tag {FREEZE_TAG} is missing or these files "
                         f"differ from it: {', '.join(changed)}")


# ------------------------------------------------------------ whole split

def remove_generated_repository(repo):
    """Delete a repository, but only if this script created it."""
    if not (repo / ".git" / MARKER).is_file():
        raise SystemExit(f"Refusing to delete {repo}: it was not created by this script.")

    def make_writable(function, path, _error):
        os.chmod(path, stat.S_IWRITE)   # Git object files are read-only on Windows
        function(path)

    shutil.rmtree(repo, onexc=make_writable)


def generate_split(split, output_dir, truth_path, replace=False):
    """Generate all repositories of one split and write the ground-truth CSV."""
    if split != "dev":
        require_freeze()   # before anything is created or deleted
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    output_dir = pathlib.Path(output_dir).resolve()
    repositories = config["splits"][split]

    existing = [output_dir / r["name"] for r in repositories if (output_dir / r["name"]).exists()]
    if existing and not replace:
        names = ", ".join(str(path) for path in existing)
        raise SystemExit(f"Output already exists: {names}\nUse --replace to generate it again.")
    for path in existing:   # check all of them before deleting any of them
        if not (path / ".git" / MARKER).is_file():
            raise SystemExit(f"Refusing to delete {path}: it was not created by this script.")
    for path in existing:
        remove_generated_repository(path)

    rows = []
    for entry in repositories:
        rows += generate_repository(output_dir / entry["name"], entry["name"],
                                    entry["seed"], split, config)

    with open(truth_path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main():
    parser = argparse.ArgumentParser(description="Generate the synthetic benchmark.")
    # "test" is refused by generate_split() until the freeze tag exists.
    parser.add_argument("--split", choices=["dev", "test"], required=True)
    parser.add_argument("--replace", action="store_true",
                        help="delete and recreate repositories made by this script")
    args = parser.parse_args()

    output_dir = BENCHMARK_DIR / "generated"
    truth_path = BENCHMARK_DIR / f"ground_truth_{args.split}.csv"
    rows = generate_split(args.split, output_dir, truth_path, replace=args.replace)

    positives = sum(r["label"] == "positive" for r in rows)
    print(f"Wrote {len(rows)} ground-truth rows to {truth_path}")
    print(f"Positives: {positives}   Negatives: {len(rows) - positives}")
    print(f"Repositories are in {output_dir}")


if __name__ == "__main__":
    main()

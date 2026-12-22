"""Check the proposed change against the branch it will enter."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

LIMIT = 300
SOURCE = frozenset("""
    .py .pyi .js .jsx .cjs .mjs .ts .tsx .mts .cts .html .css .scss .vue .svelte
    .sh .bash .ps1 .cmd .bat .sql .go .rs .rb .php .java .kt .kts .swift .dart
    .c .h .cpp .hpp .cs .yml .yaml .lua .gradle
""".split())
SPECIAL = {"Dockerfile", "Makefile", "pre-push", "pre-commit", "commit-msg"}


def git(*args):
    return subprocess.check_output(["git", *args])


def paths(*args):
    return {Path(os.fsdecode(name)) for name in git(*args).split(b"\0") if name}


def changed_files(base):
    # Treat renames as additions so moving an oversized file cannot hide it.
    changed = paths("diff", "--no-renames", "--diff-filter=AMT", "--name-only",
                    "-z", base, "--")
    return changed | paths("ls-files", "--others", "--exclude-standard", "-z")


def pull_request_base(event):
    pr = event["pull_request"]
    base, head = pr["base"], pr["head"]
    if base["ref"] == "development":
        if head["ref"] in {"main", "development"}:
            raise ValueError("Start a short-lived task branch from development.")
    elif base["ref"] == "main":
        repo = event["repository"]
        if head["ref"] != "development" or head["repo"]["id"] != repo["id"]:
            raise ValueError("Release from this repository's development branch.")
        approval = f"Manually verified {head['sha']}"
        if (pr["user"]["login"] != repo["owner"]["login"]
                or event["sender"]["login"] != repo["owner"]["login"]
                or approval not in (pr["body"] or "").splitlines()):
            raise ValueError(f"After owner testing, record this line in the release PR: {approval}")
    else:
        raise ValueError("Unexpected pull request target.")
    return base["sha"]


def ci_base(event):
    if "pull_request" in event:
        return pull_request_base(event)
    branch = event["ref"]
    if branch == "refs/heads/main":
        before = event.get("before")
        return before if before and before.strip("0") else "HEAD^"
    target = "main" if branch == "refs/heads/development" else "development"
    return git("merge-base", "HEAD", f"origin/{target}").decode().strip()


def check(files):
    violations = 0
    checked = 0
    for path in sorted(files):
        if path.name not in SPECIAL and path.suffix.lower() not in SOURCE:
            continue
        if path.is_symlink() or not path.is_file():
            continue
        with path.open(encoding="utf-8-sig") as source:
            count = sum(1 for _ in source)
        checked += 1
        if count > LIMIT:
            print(f"{str(path)!r} has {count} lines. Split it by responsibility.")
            violations += 1
    print(f"Checked {checked} source files. {violations} over {LIMIT} lines.")
    return int(violations > 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--base", default="origin/development", help="local comparison ref")
    mode.add_argument("--all", action="store_true", help="audit all tracked files")
    mode.add_argument("--ci", action="store_true", help="use the GitHub event")
    args = parser.parse_args()
    os.chdir(Path(__file__).resolve().parents[2])
    if args.all:
        return check(paths("ls-files", "-z"))
    if args.ci:
        with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as stream:
            base = ci_base(json.load(stream))
    else:
        base = git("merge-base", "HEAD", args.base).decode().strip()
    return check(changed_files(base))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))

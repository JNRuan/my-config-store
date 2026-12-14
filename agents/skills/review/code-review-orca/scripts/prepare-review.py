from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from time import strftime


def git_output(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True).removesuffix("\n")


def resolve_commit(ref: str) -> str:
    return git_output("rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}")


def find_merge_base(base: str, head: str) -> str:
    try:
        result = git_output("merge-base", "--all", base, head)
    except subprocess.CalledProcessError as error:
        raise RuntimeError(
            "Could not determine a merge base for the review."
        ) from error
    if "\n" in result:
        raise RuntimeError("Multiple merge bases. Specify the intended comparison.")
    return result


def has_changes(merge_base: str, head: str) -> bool:
    status = subprocess.call(
        [
            "git",
            "diff",
            "--no-ext-diff",
            "--no-textconv",
            "--quiet",
            merge_base,
            head,
            "--",
        ]
    )
    if status not in (0, 1):
        raise RuntimeError(f"Git could not compare the revisions (exit {status}).")
    return status == 1


def create_review_dir(top: Path, slug: str, ticket: str | None) -> Path:
    agents = top / ".agents"
    root = agents / "review"
    for directory in (agents, root):
        if directory.is_symlink():
            raise RuntimeError(f"Refusing to follow symlinks in {directory}.")
        directory.mkdir(mode=0o700, exist_ok=True)

    timestamp = strftime("%Y%m%d-%H%M")
    description = f"{ticket}-{slug}" if ticket else slug
    prefix = f"{timestamp}-{description}"
    candidate = root / prefix
    suffix = 1
    while True:
        try:
            candidate.mkdir(mode=0o700)
            return candidate
        except FileExistsError:
            suffix += 1
            candidate = root / f"{prefix}-{suffix}"


def main(args: list[str]) -> int:
    if len(args) not in (2, 3):
        raise ValueError("Usage: prepare-review.py BASE SLUG [TICKET]")
    base, slug = args[:2]
    ticket = args[2] if len(args) == 3 else None
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise ValueError("Use a short lowercase, hyphenated description.")
    if ticket and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", ticket):
        raise ValueError("Use a ticket ID without spaces or path separators.")

    top = Path(git_output("rev-parse", "--show-toplevel"))
    base_sha = resolve_commit(base)
    head_sha = resolve_commit("HEAD")
    merge_base = find_merge_base(base_sha, head_sha)
    if not has_changes(merge_base, head_sha):
        print("No committed changes to review.")
        return 0

    review_dir = create_review_dir(top, slug, ticket)
    print(f"BASE_SHA={base_sha}")
    print(f"MERGE_BASE={merge_base}")
    print(f"HEAD_SHA={head_sha}")
    print(f"REVIEWDIR={review_dir}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
    except (OSError, RuntimeError, ValueError) as error:
        sys.exit(str(error))

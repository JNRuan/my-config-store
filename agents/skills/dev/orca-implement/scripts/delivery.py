"""List selected run artefacts and inspect the Git index, final commit or local PR receipt."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path

from approvals import asset_file, verify
from run_state import (
    Record,
    check_sha,
    commit_state,
    load_manifest,
    progress,
    read_object,
    run_file,
)


def git(wt: Path, *args: str) -> bytes:
    return subprocess.run(
        ["git", *args], cwd=wt, stdout=subprocess.PIPE, check=True
    ).stdout


def selected(root: Path, state: Record) -> dict[str, Path]:
    verify(root, state, "plan")
    paths = {"run-state.json", "summary.md", "review.html"}
    if state["artifacts"]["review"] != "review.html":
        raise ValueError("Unexpected final review path")
    for role in ("brief", "plan"):
        receipt = state["approvals"][role]
        paths.add(receipt["path"])
        paths.update(item["path"] for item in receipt["assets"])
    for name in state["delivery_assets"]:
        asset_file(root, name)
        paths.add(name)
    for number, entry in enumerate(state["review_rounds"], 1):
        name = f"review/review-r{number}.md"
        if entry["round"] != number or entry["review_path"] != name:
            raise ValueError(f"Reconcile review round {number}")
        paths.add(name)
    qa = state["qa"]
    if qa["status"] == "completed":
        if qa["review_path"] != "review/qa-review.md":
            raise ValueError("Reconcile QA review")
        paths.add(qa["review_path"])
    wt = Path(state["integration_worktree"]["path"]).resolve()
    return {
        str(path.relative_to(wt)): path
        for path in (run_file(root, name) for name in sorted(paths))
    }


def check_diff(wt: Path, expected: dict[str, Path], *revisions: str) -> None:
    """Inspect the whole diff. Check raw Git blobs to detect filters or stale staged bytes."""
    raw = git(
        wt, "diff", "--raw", "-z", "--no-abbrev", "--no-renames", *revisions, "--"
    )
    fields = iter(raw.split(b"\0")[:-1])
    seen = set()
    for header in fields:
        name = os.fsdecode(next(fields))
        old_mode, mode, _, blob, status = header.split()
        if (
            name not in expected
            or (status != b"A" and not (status == b"M" and old_mode == mode))
            or mode != b"100644"
        ):
            raise ValueError(f"Unexpected change to {name!r}")
        if git(wt, "cat-file", "blob", blob.decode()) != expected[name].read_bytes():
            raise ValueError(f"Contents differ for {name!r}")
        seen.add(name)
    for name in expected.keys() - seen:
        # A previously tracked artefact may already have the intended bytes.
        tree = revisions[-1]
        if not git(wt, "--literal-pathspecs", "ls-tree", tree, "--", name).startswith(
            b"100644 blob "
        ):
            raise ValueError(f"Missing artefact {name}")
        if git(wt, "cat-file", "blob", f"{tree}:{name}") != expected[name].read_bytes():
            raise ValueError(f"Unstaged artefact {name}")


def check_clean(wt: Path, expected: dict[str, Path]) -> None:
    if git(wt, "diff", "--cached", "--name-only", "-z", "HEAD", "--"):
        raise ValueError("Index already contains changes. Reconcile before staging")
    changes = git(
        wt, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames"
    )
    for row in changes.split(b"\0")[:-1]:
        if os.fsdecode(row[3:]) not in expected or row[:2] not in {b" M", b"??"}:
            raise ValueError("Unexpected worktree changes")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=(
            "files",
            "prepare",
            "stage",
            "verify-index",
            "verify-commit",
            "record",
            "verify-receipt",
        ),
    )
    parser.add_argument("root", type=Path)
    parser.add_argument("--url")
    args = parser.parse_args()
    root = args.root.resolve()
    state = load_manifest(root)
    wt = Path(
        os.fsdecode(git(root, "rev-parse", "--show-toplevel")).rstrip("\n")
    ).resolve()
    if (
        root != wt / ".agents/orca/orchestration" / state["run_name"]
        or wt != Path(state["integration_worktree"]["path"]).resolve()
    ):
        raise ValueError("Wrong integration worktree")
    if (
        git(wt, "branch", "--show-current").decode().strip()
        != state["integration_worktree"]["branch"]
    ):
        raise ValueError("Wrong integration branch")
    expected = selected(root, state)
    if args.action == "files":
        print(json.dumps(list(expected), indent=2))
        return
    head = git(wt, "rev-parse", "HEAD").decode().strip()
    if args.action == "prepare":
        if (
            state["phase"] != "pr"
            or state["status"] != "active"
            or state.get("implementation_head") != head
        ):
            raise ValueError(
                "Confirm phase, status and implementation SHA before freezing"
            )
        check_clean(wt, expected)
        if not state["code_review_complete"] or state["qa"]["status"] == "pending":
            raise ValueError("Record review and QA outcomes before delivery")
        state["status"] = "ready_for_pr"
        commit_state(root, state, "Prepared delivery snapshot")
        print(json.dumps(list(expected), indent=2))
        return
    if state["status"] != "ready_for_pr":
        raise ValueError("Prepare the delivery snapshot first")
    parent = state["implementation_head"]
    check_sha(parent)
    if args.action in {"stage", "verify-index"}:
        if head != parent:
            raise ValueError("HEAD differs from implementation HEAD")
        if args.action == "stage":
            check_clean(wt, expected)
            git(wt, "--literal-pathspecs", "add", "-f", "--", *expected)
        check_diff(wt, expected, "--cached", head)
    else:
        if git(wt, "rev-list", "--parents", "-1", head).decode().split() != [
            head,
            parent,
        ]:
            raise ValueError(
                "Expected one artefact commit directly on implementation HEAD"
            )
        check_diff(wt, expected, parent, head)
        if args.action == "record":
            if not args.url or not args.url.startswith("https://"):
                parser.error("Supply --url after GitHub verification")
            path = root / "scratch/publication.json"
            receipt = {"head": head, "pr_url": args.url, "implementation_head": parent}
            if path.exists():
                if read_object(run_file(root, "scratch/publication.json")) != receipt:
                    raise ValueError("Existing receipt differs. Reconcile with GitHub")
            else:
                with path.open("x", encoding="utf-8") as output:
                    json.dump(receipt, output, indent=2)
            progress(root, "Recorded verified PR")
        if args.action == "verify-receipt":
            receipt = read_object(run_file(root, "scratch/publication.json"))
            if (
                receipt["head"] != head
                or not receipt["pr_url"].startswith("https://")
                or receipt.get("implementation_head", parent) != parent
            ):
                raise ValueError("Reconcile the local receipt with GitHub")
    print(f"Verified {len(expected)} artefacts at {head}")


if __name__ == "__main__":
    try:
        main()
    except (
        KeyError,
        OSError,
        TypeError,
        ValueError,
        subprocess.CalledProcessError,
    ) as error:
        raise SystemExit(str(error)) from error

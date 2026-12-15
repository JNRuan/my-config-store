"""Initialise and atomically save coordinator-owned Orca run records."""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

Record = dict[str, Any]
TEMPLATE = Path(__file__).resolve().parents[1] / "references/templates/run-state.json"
IDENTITY = {
    "orca_run_id",
    "source",
    "base_ref",
    "start_ref",
    "base_sha",
    "start_sha",
    "integration_worktree",
}
FROZEN = {"ready_for_pr", "pr", "no_change", "failed", "blocked"}
PHASES = {
    "setup",
    "scout",
    "understanding",
    "plan",
    "plan_gate",
    "build",
    "verification",
    "code_review",
    "qa",
    "pr",
}


def run_file(root: Path, name: str) -> Path:
    """Accept only canonical run-relative paths to regular files, without symlinks."""
    relative = Path(name)
    if relative.is_absolute() or ".." in relative.parts or name != relative.as_posix():
        raise ValueError(f"Invalid run path {name!r}")
    path = root / relative
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"Missing or unsafe run file {name!r}")
    return path


def read_object(path: Path) -> Record:
    data = json.loads(path.read_bytes())
    if not isinstance(data, dict):
        raise TypeError(f"Expected a JSON object in {path}")
    return data


def load_manifest(root: Path) -> Record:
    return read_object(run_file(root, "run-state.json"))


def initialise(root: Path, inputs: Record) -> Record:
    if not IDENTITY <= inputs.keys() or inputs.keys() - IDENTITY - {"terminals"}:
        raise ValueError(f"Supply {sorted(IDENTITY)} and optional terminals")
    state = read_object(TEMPLATE)
    state.update({key: inputs[key] for key in IDENTITY})
    state.update(
        run_name=root.name,
        started_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    )
    wt = inputs["integration_worktree"]
    state["resources"]["terminals"] = inputs.get("terminals", [])
    state["resources"]["worktrees"].append(
        {
            "id": wt["id"],
            "path": wt["path"],
            "branch": wt["branch"],
            "kind": "integration",
            "status": "active",
        }
    )
    return state


def assignments(state: Record) -> Iterator[Record]:
    yield from state["tasks"]
    for group in state["phase_dispatches"].values():
        yield from group
    yield state["qa"]


def fill_missing(record: Record, defaults: Record) -> None:
    for key, value in defaults.items():
        if isinstance(value, dict) and key in record:
            fill_missing(record[key], value)
        else:
            record.setdefault(key, value)


def migrate(root: Path, state: Record) -> Record:
    """Produce an editable candidate. Only the coordinator can reconcile historical evidence."""
    if state.get("schema_version", 1) not in range(1, 7):
        raise ValueError("Migration requires an earlier manifest")
    for role in ("brief", "plan"):
        legacy = f"plan/{role}.md"
        if (root / legacy).is_file():
            state.setdefault("artifacts", {}).setdefault(role, legacy)
    fill_missing(state, read_object(TEMPLATE))
    old_version = state.get("schema_version", 1)
    state["schema_version"] = 7
    for item in assignments(state):
        for field in ("model", "effort"):
            if field in item:
                item[f"requested_{field}"] = item.pop(field)
            item.setdefault(f"requested_{field}", None)
            item.setdefault(f"observed_{field}", None)
        item.setdefault("attempts", [])
        item.setdefault("recovery_retries", 0)
    for task in state["tasks"]:
        task.setdefault("contributors", [])
    for entry in state["plan_review"]["rounds"]:
        entry.setdefault("expected_critics", 2 if old_version < 6 else 1)
    for entry in state["review_rounds"]:
        entry.setdefault("scope", "full")
    return state


def validate(root: Path, state: Record) -> None:
    if state.get("schema_version") != 7 or state.get("run_name") != root.name:
        raise ValueError("Expected schema 7 and a matching run name")
    for key, default in read_object(TEMPLATE).items():
        if key not in state or (
            default is not None
            and not isinstance(state[key], type(default))
            and key != "code_review_cap"
        ):
            raise ValueError(f"Missing or invalid field {key}")
    if state["phase"] not in PHASES or state["status"] not in FROZEN | {
        "active",
        "awaiting_input",
        "interrupted",
    }:
        raise ValueError("Unknown phase or status")
    if state["code_review_cap"] not in ("pending", 1, 2, 3, 5):
        raise ValueError("Invalid review cap")
    if (
        not all(state[key] for key in IDENTITY - {"start_ref"})
        or not state["started_at"]
    ):
        raise ValueError("Missing run identity")
    wt = state["integration_worktree"]
    if wt["origin"] not in ("created", "adopted") or not wt["id"] or not wt["branch"]:
        raise ValueError("Incomplete integration worktree")
    if root != Path(wt["path"]).resolve() / ".agents/orca/orchestration" / root.name:
        raise ValueError("Run directory does not match integration worktree")
    ids = set()
    for item in assignments(state):
        identifier = item.get("task_id")
        if identifier:
            if identifier in ids:
                raise ValueError("Assignment IDs must be unique")
            ids.add(identifier)
        if item["recovery_retries"] not in range(4):
            raise ValueError("Expected 0 to 3 operational retries")
    for field in ("base_sha", "start_sha"):
        check_sha(state[field])
    if state["status"] == "pr":
        raise ValueError("Legacy publication status is read-only")
    if state["status"] == "ready_for_pr":
        if state["phase"] != "pr" or not isinstance(state["pr_draft"], bool):
            raise ValueError("Record the PR readiness decision first")
        check_sha(state["implementation_head"])
        from approvals import verify

        verify(root, state, "plan")


def check_sha(sha: str) -> None:
    if not re.fullmatch(r"[a-f0-9]{40}(?:[a-f0-9]{24})?", sha):
        raise ValueError("Expected a full Git commit SHA")


def save(root: Path, state: Record, initial: bool) -> None:
    validate(root, state)
    if initial:
        root.mkdir(parents=True, exist_ok=True)
        if any(root.iterdir()):
            raise ValueError("Run directory already in use")
        for subdir in (
            "plan/assets",
            "tasks",
            "review",
            "screenshots",
            "scratch/outputs",
            "scratch/history",
        ):
            (root / subdir).mkdir(parents=True)
    target = root / "run-state.json"
    with NamedTemporaryFile(dir=root, delete=False) as stream:
        temp = Path(stream.name)
        stream.write(
            (
                json.dumps(state, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
            ).encode()
        )
    try:
        if initial:
            os.link(temp, target)
        else:
            temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)


TRANSITIONS = {
    "pending": {"ready", "failed"},
    "ready": {"dispatched", "failed"},
    "dispatched": {"completed", "ready", "failed"},
    "completed": {"dispatched", "integrated", "no_change", "failed"},
    "integrated": {"merged", "failed"},
}
COLLECTIONS = {
    "tasks": "task_id",
    "worktrees": "id",
    "terminals": "handle",
    "browser_pages": "browserPageId",
    "review_rounds": "round",
    "rounds": "round",
    "decisions": "id",
}
PROTECTED = IDENTITY | {
    "started_at",
    "run_name",
    "schema_version",
    "revision",
    "approvals",
    "approval_history",
    "problems",
    "artifacts",
    "build_owned_task_ids",
}


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def task_for(state: Record, key: str) -> Record:
    matches = [item for item in assignments(state) if item.get("task_id") == key]
    if len(matches) != 1:
        raise ValueError(f"Expected one recorded assignment for {key}")
    return matches[0]


def apply_fields(target: Record, changes: Record, section: str = "") -> None:
    """Merge partial records by stable identity. Lists of evidence and history only grow."""
    for key, value in changes.items():
        old = target.get(key)
        if key == "recovery_retries" and old is not None and value < old:
            raise ValueError("Cannot reset worker retries")
        if (
            key in {"merge_commit", "starting_commit", "task_id"}
            and old
            and old != value
        ):
            raise ValueError(f"Cannot replace recorded {key}")
        if isinstance(old, dict):
            if not isinstance(value, dict):
                raise TypeError(f"Expected object for {key}")
            apply_fields(old, value, key)
        elif (
            isinstance(old, list) and section != "cleanup" and key != "delivery_assets"
        ):
            if not isinstance(value, list):
                raise TypeError(f"Expected list for {key}")
            identity = (
                "task_id" if section == "phase_dispatches" else COLLECTIONS.get(key)
            )
            for entry in value:
                if identity:
                    if not entry.get(identity):
                        raise ValueError(f"Missing {identity} for {key}")
                    existing = next(
                        (row for row in old if row[identity] == entry[identity]), None
                    )
                    if existing is not None:
                        apply_fields(existing, entry, key)
                        continue
                    if identity == "task_id":
                        entry.setdefault("recovery_retries", 0)
                        entry.setdefault("active_task_id", entry["task_id"])
                if entry not in old:
                    old.append(entry)
        else:
            target[key] = value


def progress(root: Path, message: str) -> None:
    """The page is disposable. An unsuccessful render must never replay a mutation."""
    try:
        with (root / "timeline.md").open("a", encoding="utf-8") as log:
            log.write(f"- {now()} {' '.join(message.split())}\n")
        subprocess.run(
            [
                sys.executable,
                str(Path(__file__).with_name("render-run-page.py")),
                str(root),
            ],
            stdout=subprocess.DEVNULL,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"Local progress display failed: {error}", file=sys.stderr)


def commit_state(
    root: Path, state: Record, event: str, *, migration: bool = False
) -> None:
    with (root / "scratch/state.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        previous = load_manifest(root)
        if previous["status"] in FROZEN:
            raise ValueError("Frozen or terminal run")
        if migration != (previous.get("schema_version", 1) < 7):
            raise ValueError("Use migrate and import for older runs only")
        if previous.get("revision", 0) != state["revision"]:
            raise ValueError("State advanced. Reconcile before continuing")
        for key in IDENTITY | {"started_at", "run_name"}:
            if migration and key == "integration_worktree":
                if any(
                    state[key].get(k) != v for k, v in previous.get(key, {}).items()
                ):
                    raise ValueError("Cannot replace recorded worktree details")
            elif key in previous and previous[key] != state[key]:
                raise ValueError(f"Cannot change {key}")
        if not migration:
            if (
                state["phase"] in {"build", "verification", "code_review", "qa", "pr"}
                and state["phase"] != previous["phase"]
                and state["status"] == "active"
            ):
                from approvals import verify

                verify(root, state, "plan")
            if (
                isinstance(state["code_review_cap"], int)
                and len(state["review_rounds"]) > state["code_review_cap"]
            ):
                raise ValueError("Review cap exceeded")
            before = {t["task_id"]: t for t in previous["tasks"]}
            for task in state["tasks"]:
                prior = before.get(task["task_id"])
                status = task["status"]
                if prior and any(
                    prior.get(key) != task.get(key)
                    for key in ("seq", "slug", "kind", "dependency_task_ids")
                ):
                    raise ValueError("Preserve task identity and dependencies")
                if prior is None:
                    if status not in {"pending", "ready"}:
                        raise ValueError("Register a pending or ready task first")
                elif status != prior["status"] and status not in TRANSITIONS.get(
                    prior["status"], set()
                ):
                    raise ValueError(
                        f"Invalid task transition {prior['status']} -> {status}"
                    )
                if status in {"integrated", "merged"}:
                    check_sha(task["merge_commit"])
                entering = status in {"ready", "dispatched"} and (
                    not prior or status != prior["status"]
                )
                if entering and any(
                    task_for(state, key)["status"] not in {"merged", "no_change"}
                    for key in task.get("dependency_task_ids", [])
                ):
                    raise ValueError("Task dependencies are not verified")
        state["build_owned_task_ids"] = [t["task_id"] for t in state["tasks"]]
        state["revision"] += 1
        save(root, state, False)
        progress(root, event)


def problem(state: Record, data: Record) -> None:
    attempts = state["problems"].setdefault(data["id"], [])
    if "approach" in data:
        if len(attempts) >= 3 or (attempts and "outcome" not in attempts[-1]):
            raise ValueError("Problem limit reached or previous attempt unfinished")
        attempts.append(
            {
                "at": now(),
                "phase": state["phase"],
                "round": len(state["review_rounds"]),
                "approach": data["approach"],
            }
        )
    elif attempts and "outcome" not in attempts[-1]:
        attempts[-1].update(outcome=data["outcome"], evidence=data["evidence"])
    else:
        raise ValueError("No unfinished correction")


def summary(root: Path, state: Record) -> Record:
    from approvals import verify

    out = {
        key: state.get(key)
        for key in (
            "run_name",
            "phase",
            "status",
            "revision",
            "implementation_head",
            "cleanup",
            "qa_policy",
            "code_review_cap",
            "code_review_complete",
        )
    }
    for role in ("brief", "plan"):
        try:
            verify(root, state, role)
            out[role] = "verified"
        except (ValueError, TypeError, KeyError, OSError) as error:
            out[role] = str(error)
    wt = Path(state["integration_worktree"]["path"])
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=wt,
        capture_output=True,
        text=True,
        check=False,
    )
    out["head"] = result.stdout.strip() if result.returncode == 0 else "unknown"
    done = {
        t["task_id"] for t in state["tasks"] if t["status"] in {"merged", "no_change"}
    }
    out["completed"] = sorted(done)
    out["ready"] = [
        t["task_id"]
        for t in state["tasks"]
        if t["status"] in {"pending", "ready"}
        and set(t.get("dependency_task_ids", [])) <= done
    ]
    out["assignments"] = [
        {
            k: t[k]
            for k in (
                "task_id",
                "active_task_id",
                "status",
                "dispatch_status",
                "active_dispatch_id",
                "dispatch_id",
                "handoff",
                "recovery_retries",
                "merge_commit",
            )
            if k in t
        }
        for t in assignments(state)
        if t.get("task_id")
        and t["task_id"] not in done
        and not (t.get("role") and t.get("status") == "completed")
    ]
    out["fixes"] = {
        key: {"remaining": 3 - len(items), "latest": items[-1]}
        for key, items in state["problems"].items()
        if items
    }
    out["review_rounds_used"] = len(state["review_rounds"])
    cap = state["code_review_cap"]
    if isinstance(cap, int):
        out["remaining_reviews"] = cap - out["review_rounds_used"]
    for assignment in out["assignments"]:
        assignment["remaining_retries"] = 3 - assignment.get("recovery_retries", 0)
    out["qa"] = state["qa"]["status"]
    out["last_evidence"] = state["verification"]["evidence"][-1:]
    out["verification_gaps"] = {
        key: value
        for key, value in state["verification"].get("remaining", {}).items()
        if value
    }
    out["publication_receipt"] = (root / "scratch/publication.json").is_file()
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=(
            "init",
            "migrate",
            "import",
            "show",
            "resume",
            "phase",
            "update",
            "task",
            "evidence",
            "incident",
            "fix",
        ),
    )
    parser.add_argument("root", type=Path)
    parser.add_argument("key", nargs="?")
    parser.add_argument("--input", type=Path)
    parser.add_argument("--event")
    args = parser.parse_args()
    root = args.root.resolve()
    action = args.action
    data = read_object(args.input) if args.input else {}
    if action == "init":
        save(root, initialise(root, data), True)
        progress(root, "Run initialised")
        return
    state = load_manifest(root)
    if action == "show":
        print(json.dumps(state, indent=2))
        return
    if action == "migrate":
        if state["status"] in FROZEN:
            raise ValueError("Frozen or terminal run")
        print(json.dumps(migrate(root, state), indent=2))
        return
    if action == "resume":
        if state.get("schema_version", 1) < 7:
            print("Historical manifest. Reconcile using references/run-state.md")
            return
        print(json.dumps(summary(root, state), indent=2))
        return
    if action == "phase":
        if args.key not in PHASES:
            parser.error("Supply the phase")
        state["phase"] = args.key
    elif not data:
        parser.error("--input must supply a nonempty JSON object")
    elif action == "import":
        state = data
    elif action == "fix":
        problem(state, data)
    elif action == "evidence":
        check_sha(data["head"])
        state["verification"]["evidence"].append({"recorded_at": now(), **data})
    elif action == "incident":
        state["incidents"].append({"at": now(), **data})
    elif action == "task":
        target = task_for(state, args.key)
        if data.keys() & {"task_id", "dependency_task_ids", "seq", "slug", "kind"}:
            parser.error("Cannot replace assignment identity or dependencies")
        apply_fields(target, data)
    elif action == "update":
        if data.get("status") == "awaiting_input" and data.get(
            "phase", state["phase"]
        ) not in {"understanding", "plan_gate"}:
            parser.error("Only human review gates await input")
        if data.get("status") == "ready_for_pr":
            parser.error("Use delivery.py prepare to freeze the run")
        if data.keys() & PROTECTED or data.keys() - state.keys():
            raise ValueError("Unknown or protected manifest field")
        apply_fields(state, data)
    commit_state(
        root,
        state,
        args.event or f"{action} {args.key or state['phase']}",
        migration=action == "import",
    )


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, TypeError, ValueError) as error:
        raise SystemExit(str(error)) from error

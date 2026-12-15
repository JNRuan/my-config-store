"""Prepare run-owned assignments and make a single supervised Orca handoff."""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
from pathlib import Path
from string import Template
from uuid import uuid4

from approvals import verify
from run_state import (
    TEMPLATE,
    Record,
    commit_state,
    load_manifest,
    now,
    run_file,
    task_for,
)


def orca(*args: str) -> Record:
    binary = os.environ.get("ORCA_CLI_COMMAND") or "orca"
    result = subprocess.run(
        [binary, *args, "--environment", "local", "--json"],
        stdout=subprocess.PIPE,
        check=False,
    )
    try:
        data = json.loads(result.stdout)
    except ValueError as error:
        raise ValueError(
            "Unreadable Orca receipt. Inspect the request before retrying"
        ) from error
    if result.returncode or data.get("ok") is False:
        print(json.dumps(data))
        raise ValueError("Reconcile the Orca receipt. Do not repeat the operation")
    receipt = data.get("result", data)
    if not isinstance(receipt, dict):
        print(json.dumps(data))
        raise TypeError("Unexpected receipt. Reconcile the operation with Orca")
    return receipt


def dedicated(state: Record, item: Record) -> bool:
    return item is state["qa"] or item in state["tasks"]


def prepare(root: Path, state: Record, item: Record, content: Path | None) -> None:
    verify(root, state, "plan")
    if item is not state["qa"] and item.get("status") not in {"ready", "completed"}:
        raise ValueError("Only prepare a ready task or a settled follow-up")
    if not dedicated(state, item):
        raise ValueError("Phase workers use their own context templates")
    if item.get("handoff") not in {None, "settled", "prepared"}:
        raise ValueError("Reconcile the current handoff first")
    output = root / "scratch/outputs" / uuid4().hex
    if output.resolve() != output:
        raise ValueError("Unsafe output location")
    output.mkdir()
    item["output_dir"] = str(output)
    if item is state["qa"]:
        (output / "screenshots").mkdir()
        item["report_path"] = str(root / "scratch/qa-findings.md")
    else:
        title = f"{item['seq']}-{item['slug']}"
        if not content or not re.fullmatch(r"[A-Za-z0-9_-]+", title):
            raise ValueError("Supply --content and a safe task title")
        deps = [task_for(state, key) for key in item.get("dependency_task_ids", [])]
        if any(dep["status"] not in {"merged", "no_change"} for dep in deps):
            raise ValueError("Dependencies are not verified")
        template = Template(
            TEMPLATE.with_name("agent-task-template.md").read_text(encoding="utf-8")
        )
        packet = template.substitute(
            title=title,
            run=state["run_name"],
            worktree=item["worktree_path"],
            branch=item["branch"],
            brief=root / state["artifacts"]["brief"],
            plan=root / state["artifacts"]["plan"],
            dependencies=", ".join(str(dep["report_path"]) for dep in deps) or "none",
            tooling=json.dumps(state["tooling"], indent=2, ensure_ascii=False),
            content=content.read_text(encoding="utf-8"),
            report=output / "report.md",
        )
        path = root / f"tasks/{title}-agent-task.md"
        if path.resolve() != path:
            raise ValueError("Unsafe packet path")
        if path.exists():
            with (root / f"scratch/history/{title}-{uuid4().hex}.md").open(
                "x", encoding="utf-8"
            ) as prior:
                prior.write(path.read_text(encoding="utf-8"))
        path.write_text(packet, encoding="utf-8")
        item["agent_task_path"] = str(path)
        item["report_path"] = str(root / f"tasks/{title}-report.md")
    item["handoff"] = "prepared"
    commit_state(root, state, f"Prepared assignment {item['task_id'] or 'QA'}")
    print(output)


def launch_command(root: Path, item: Record, isolated: bool) -> str:
    model = item["requested_model"]
    effort = item["requested_effort"]
    if model not in {
        "opus",
        "fable",
        "gpt-6-luna",
        "gpt-6.2-sol",
        "gpt-6.3-astra",
    } or effort not in {"medium", "high", "xhigh"}:
        raise ValueError("Check model and effort against routing.md")
    claude = model in {"opus", "fable"}
    agent = "claude" if claude else "codex"
    command = ["n" + agent]
    if isolated:
        output = Path(item["output_dir"])
        if (
            not output.is_dir()
            or output.resolve() != output
            or output.parent != root / "scratch/outputs"
        ):
            raise ValueError("Prepare an isolated output directory first")
        command = [
            "nono",
            "run",
            "--profile",
            "my-" + agent,
            "--allow-cwd",
            "--allow-gpu",
            "--read",
            str(root),
            "--allow",
            str(output),
            "--",
            agent,
        ]
    command.extend(["--model", model])
    if claude:
        command.extend(["--effort", effort, "--permission-mode", "bypassPermissions"])
    else:
        command.extend(
            [
                "-c",
                f'model_reasoning_effort="{effort}"',
                "--sandbox",
                "danger-full-access",
                "--ask-for-approval",
                "never",
            ]
        )
        if isolated:
            command.extend(["--add-dir", str(output)])
    return shlex.join(command)


def start(
    root: Path, state: Record, item: Record, retry: str | None, existing: bool
) -> None:
    isolated = dedicated(state, item)
    qa = item is state["qa"]
    key = "dispatch_id" if qa else "active_dispatch_id"
    status = "dispatch_status" if qa else "status"
    if isolated:
        verify(root, state, "plan")
    if not item.get("active_task_id"):
        raise ValueError("Record the current Orca task before launch")
    if isolated and not qa:
        run_file(root, str(Path(item["agent_task_path"]).relative_to(root)))
    if existing:
        if item.get("handoff") != "unassigned" or retry:
            raise ValueError("Only resume a confirmed unassigned terminal")
    else:
        if item.get("handoff") not in (
            {"prepared"} if isolated else {None, "settled", "prepared"}
        ):
            raise ValueError("Inspect the existing launch before another start")
        if item[status] not in (
            {"ready", "completed"} if isolated and not qa else {"pending", "failed"}
        ):
            raise ValueError("Reconcile assignment status first")
        if (
            item.get(key)
            and not retry
            and item["active_task_id"] == item.get("last_started_task", item["task_id"])
        ):
            raise ValueError(
                "Use the recorded failed dispatch or a distinct authorised follow-up"
            )
        if retry:
            if retry != item.get(key) or item["recovery_retries"] >= 3:
                raise ValueError("Invalid retry identity or no retries left")
            item["recovery_retries"] += 1
        if item.get(key):
            if not any(a.get(key) == item[key] for a in item.get("attempts", [])):
                raise ValueError(
                    "Record the settled attempt and its outcome before replacement"
                )
            item.setdefault("superseded_dispatch_ids", []).append(item[key])
            item[key] = None
        wt = item if isolated else state["integration_worktree"]
        path = wt["worktree_path"] if isolated else wt["path"]
        worktree_id = wt["worktree_id"] if isolated else wt["id"]
        if not any(
            w["id"] == worktree_id and w["path"] == path and w["status"] == "active"
            for w in state["resources"]["worktrees"]
        ):
            raise ValueError("Select a recorded active worktree")
        title = (
            item.get("terminal_title") or item.get("role") or item.get("slug") or "qa"
        )
        command = launch_command(root, item, isolated)
        item.update(
            handoff="launching",
            worker_handle=None,
            terminal_handle=None,
            observed_model=None,
            observed_effort=None,
            retry_of=retry,
        )
        commit_state(root, state, f"Launching {title}")
        receipt = orca(
            "terminal",
            "create",
            "--worktree",
            "path:" + path,
            "--title",
            title,
            "--command",
            command,
        )
        handle = (
            receipt.get("handle")
            or receipt.get("terminalHandle")
            or (receipt.get("terminal") or {}).get("handle")
        )
        if not handle:
            print(json.dumps(receipt))
            raise ValueError("Reconcile terminal creation before continuing")
        state["resources"]["terminals"].append(
            {
                "handle": handle,
                "title": title,
                "role": title,
                "worktree_id": worktree_id,
                "status": "open",
            }
        )
        item.update(terminal_handle=handle, handoff="unassigned")
        commit_state(root, state, f"Recorded terminal for {title}")
    handle = item["terminal_handle"]
    if not any(
        t["handle"] == handle and t["status"] == "open"
        for t in state["resources"]["terminals"]
    ):
        raise ValueError("Terminal not owned by this run")
    task = item["active_task_id"]
    args = [
        "orchestration",
        "worker-start",
        "--task",
        task,
        "--terminal",
        handle,
        "--run",
        state["orca_run_id"],
    ]
    if item.get("retry_of"):
        args.extend(["--retry-of", item["retry_of"]])
    item.update(handoff="assigning", last_started_task=task)
    commit_state(root, state, f"Assigning {task}")
    result = orca(*args)
    print(json.dumps(result))
    dispatch = (
        result.get("dispatchId")
        or result.get("dispatch_id")
        or (result.get("dispatch") or {}).get("id")
    )
    if (
        not dispatch
        or result.get("failedStage")
        or (result.get("taskId") and result["taskId"] != task)
    ):
        raise ValueError("Inspect the receipt. Do not send a duplicate assignment")
    item.update(handoff="pending", worker_handle=result.get("workerHandle"))
    item[key] = dispatch
    item[status] = "dispatched"
    commit_state(root, state, f"Dispatched {task}, confirm delivery")


def collect(root: Path, state: Record, item: Record) -> None:
    """Collect only after the coordinator confirms the worker settled and checks its evidence."""
    qa = item is state["qa"]
    key = "dispatch_id" if qa else "active_dispatch_id"
    if not item.get(key) or item.get("handoff") not in {"pending", "confirmed"}:
        raise ValueError("Expected a recorded active dispatch")
    destination = Path(item["report_path"])
    if dedicated(state, item):
        name = "qa-findings.md" if qa else "report.md"
        source = run_file(
            root, str((Path(item["output_dir"]) / name).relative_to(root))
        )
        if (
            not source.stat().st_size
            or destination.resolve() != destination
            or destination.parent != root / ("scratch" if qa else "tasks")
        ):
            raise ValueError("Check assigned report paths and contents")
        if destination.exists():
            raise ValueError(
                "Archive the previous report before collecting a new attempt"
            )
        with destination.open("xb") as target:
            target.write(source.read_bytes())
    elif not run_file(root, str(destination.relative_to(root))).stat().st_size:
        raise ValueError("Missing phase report")
    item["dispatch_status" if qa else "status"] = "completed"
    item["handoff"] = "settled"
    item.setdefault("attempts", []).append(
        {
            k: item.get(k)
            for k in (
                "active_task_id",
                key,
                "worker_handle",
                "terminal_handle",
                "requested_model",
                "requested_effort",
                "observed_model",
                "observed_effort",
                "report_path",
                "output_dir",
            )
        }
        | {"collected_at": now()}
    )
    commit_state(root, state, f"Collected {item['task_id']}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "start", "inspect", "collect"))
    parser.add_argument("root", type=Path)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--task")
    choice.add_argument("--qa", action="store_true")
    parser.add_argument("--content", type=Path)
    parser.add_argument("--retry-of")
    parser.add_argument("--existing", action="store_true")
    parser.add_argument("--settled", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    state = load_manifest(root)
    if args.qa and args.action != "prepare":
        parser.error("--qa reserves output before task registration")
    item = state["qa"] if args.qa else task_for(state, args.task)
    if args.action == "inspect":
        dispatch = item.get("active_dispatch_id") or item.get("dispatch_id")
        print(
            json.dumps(
                orca("orchestration", "worker-show", "--dispatch", dispatch)
                if dispatch
                else item,
                indent=2,
            )
        )
        return
    if state["status"] != "active":
        raise ValueError("Expected an active run")
    if state.get("schema_version") != 7:
        raise ValueError("Reconcile and migrate the active run before dispatch")
    if args.action == "prepare":
        prepare(root, state, item, args.content)
    elif args.action == "start":
        start(root, state, item, args.retry_of, args.existing)
    elif args.settled:
        collect(root, state, item)
    else:
        parser.error("Confirm current dispatch success and evidence with --settled")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, TypeError, ValueError) as error:
        raise SystemExit(str(error)) from error

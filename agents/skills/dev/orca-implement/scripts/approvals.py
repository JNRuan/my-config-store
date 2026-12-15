"""Snapshot approval inputs or check a recorded human approval against current files."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

from run_state import (
    FROZEN,
    Record,
    commit_state,
    load_manifest,
    now,
    read_object,
    run_file,
)


def asset_file(root: Path, name: str) -> Path:
    if not name.startswith("plan/assets/"):
        raise ValueError(f"Expected a plan asset, got {name!r}")
    return run_file(root, name)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot(root: Path, state: Record, role: str, assets: list[str]) -> Record:
    name = state["artifacts"][role]
    if name not in (f"plan/{role}.html", f"plan/{role}.md"):
        raise ValueError(f"Unexpected {role} path {name!r}")
    if not isinstance(assets, list) or len(set(assets)) != len(assets):
        raise ValueError("Supply a JSON array of distinct asset paths")
    binding = None
    if role == "plan":
        brief = verify(root, state, "brief")
        encoded = json.dumps(brief, sort_keys=True, separators=(",", ":")).encode()
        binding = hashlib.sha256(encoded).hexdigest()
    return {
        "path": name,
        "document_sha256": digest(run_file(root, name)),
        "assets": [
            {"path": item, "sha256": digest(asset_file(root, item))}
            for item in sorted(assets)
        ],
        "brief_receipt_sha256": binding,
    }


def verify(
    root: Path, state: Record, role: str, assets: list[str] | None = None
) -> Record:
    receipt: Record = state["approvals"][role]
    if (
        not receipt
        or not receipt["approved_at"]
        or not receipt["review"]["identity"]
        or not receipt["review"]["method"]
    ):
        raise ValueError(f"Missing human {role} approval")
    recorded = sorted(receipt["assets"], key=lambda item: item["path"])
    if assets is None:
        assets = [item["path"] for item in recorded]
    current = snapshot(root, state, role, assets)
    for key, value in current.items():
        if value != (recorded if key == "assets" else receipt[key]):
            raise ValueError(f"Stale {role} approval ({key})")
    return receipt


def discover(root: Path, state: Record, role: str, extra: list[str]) -> list[str]:
    """Collect common relative HTML, Markdown and CSS dependencies. Never fetch URLs."""
    if not isinstance(extra, list):
        raise TypeError("Expected a list of additional dependencies")
    doc = state["artifacts"][role]
    pending = [doc, *extra]
    seen: set[str] = set()
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        seen.add(name)
        path = run_file(root, name) if name == doc else asset_file(root, name)
        if path.suffix.lower() not in {".html", ".md", ".svg", ".css"}:
            continue
        for ref in re.findall(
            r"""(?:\b(?:href|src|poster)\s*=\s*|url\(\s*|\]\(|@import\s+)["']?([^'")\s<>]+)""",
            path.read_text(encoding="utf-8"),
            re.IGNORECASE,
        ):
            parts = urlsplit(ref)
            if (
                parts.scheme
                or parts.netloc
                or not parts.path
                or parts.path.startswith("/")
            ):
                continue
            target = Path(os.path.normpath(path.parent / unquote(parts.path)))
            if target.is_relative_to(root / "plan/assets"):
                pending.append(str(target.relative_to(root)))
    return sorted(seen - {doc})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=("snapshot", "capture", "record", "verify", "invalidate")
    )
    parser.add_argument("root", type=Path)
    parser.add_argument("role", choices=("brief", "plan"))
    parser.add_argument("--assets", type=Path)
    parser.add_argument("--review", type=Path)
    parser.add_argument("--reason")
    args = parser.parse_args()
    root = args.root.resolve()
    state = load_manifest(root)
    role = args.role
    receipts = state["approvals"]
    if args.action == "verify" and not args.assets:
        verify(root, state, role)
        print(f"Verified {role} receipt")
        return
    if args.action in {"record", "capture", "invalidate"} and (
        state["status"] in FROZEN
        or state["phase"] not in {"understanding", "plan", "plan_gate"}
    ):
        raise ValueError("Approval changes belong to the human review gates")
    if args.action == "invalidate":
        if not args.reason:
            parser.error("Specify the reason before revising the document")
        for key in ("plan", "brief") if role == "brief" else ("plan",):
            if receipts[key]:
                state["approval_history"].append(
                    {
                        "artifact": key,
                        "receipt": receipts[key],
                        "invalidated_at": now(),
                        "reason": args.reason,
                    }
                )
                receipts[key] = None
        state["artifacts"][role] = f"plan/{role}.html"
        commit_state(root, state, f"Revising {role}")
        return
    location = root / f"scratch/{role}-presented.json"
    if args.action == "record":
        if state["phase"] != ("understanding" if role == "brief" else "plan_gate"):
            raise ValueError("Record approval at the appropriate human gate")
        if not args.review or receipts[role]:
            parser.error("Supply --review for a pending approval")
        presented = read_object(run_file(root, str(location.relative_to(root))))
        inventory = discover(
            root, state, role, [entry["path"] for entry in presented["assets"]]
        )
        if snapshot(root, state, role, inventory) != presented:
            raise ValueError("Review inputs changed since presentation")
        receipts[role] = {
            **presented,
            "approved_at": now(),
            "review": read_object(args.review),
        }
        verify(root, state, role)
        state["status"] = "active"
        commit_state(root, state, f"Recorded human approval of {role}")
        return
    extra = json.loads(args.assets.read_bytes()) if args.assets else []
    inventory = discover(root, state, role, extra)
    if args.action == "verify":
        verify(root, state, role, inventory)
        return
    result = json.dumps(snapshot(root, state, role, inventory), indent=2)
    if args.action == "capture":
        if receipts[role] or location.is_symlink():
            raise ValueError("Expected a pending review and local capture path")
        location.write_text(result, encoding="utf-8")
    print(result)


if __name__ == "__main__":
    try:
        main()
    except (AttributeError, KeyError, OSError, TypeError, ValueError) as error:
        raise SystemExit(str(error)) from error

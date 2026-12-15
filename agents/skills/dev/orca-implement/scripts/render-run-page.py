"""Render <RUNDIR>/run-page.html from run-state.json and timeline.md.

Usage: render-run-page.py <RUNDIR>

Write the standalone local page and print its path. Read the local publication
receipt when present without changing the committed delivery snapshot.
Standard library only.
"""

from __future__ import annotations

import html
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from run_state import Record, load_manifest

try:
    from datetime import UTC
except ImportError:  # Python before 3.11
    UTC = timezone(timedelta(0), "UTC")

try:
    from zoneinfo import ZoneInfo

    LOCAL_TZ = ZoneInfo("Australia/Brisbane")  # AEST all year, no daylight shift
except (ImportError, KeyError):  # no zoneinfo module or tz database on this host
    LOCAL_TZ = timezone(timedelta(hours=10), "AEST")

PHASES = [
    ("setup", "Setup"),
    ("scout", "Scout"),
    ("understanding", "Brief"),
    ("plan", "Plan"),
    ("plan_gate", "Plan gate"),
    ("build", "Build"),
    ("verification", "Verify"),
    ("code_review", "Review"),
    ("qa", "QA"),
    ("pr", "PR"),
]
WAITING_PHASES = {"understanding", "plan_gate"}
WAITING_STATUSES = {"awaiting_input", "interrupted"}
TERMINAL_OK = {"pr", "no_change"}
TERMINAL_BAD = {"failed", "blocked"}
TEMPLATE = (
    Path(__file__).resolve().parent.parent
    / "references"
    / "templates"
    / "run-page.html"
)


def esc(value: object) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def short(sha: object) -> str:
    return sha[:7] if isinstance(sha, str) else ""


def rail(phase: str, status: str, phases: list[tuple[str, str]]) -> str:
    keys = [k for k, _ in phases]
    current = keys.index(phase) if phase in keys else -1
    out = []
    for i, (key, label) in enumerate(phases):
        if status == "no_change" and key == "pr":
            label, cls = "No PR needed", "pending"
        elif status in TERMINAL_OK or i < current:
            cls = "done"
        elif i == current:
            if status in TERMINAL_BAD:
                cls = "failed"
            elif key in WAITING_PHASES or status in WAITING_STATUSES:
                cls = "waiting"
            else:
                cls = "active"
        else:
            cls = "pending"
        state = {
            "failed": status,
            "waiting": "interrupted" if status == "interrupted" else "waiting on you",
            "active": "in progress",
        }.get(cls, "")
        small = f"<small>{esc(state)}</small>" if state else ""
        out.append(f'<li class="{cls}"><span>{esc(label)}{small}</span></li>')
    return "".join(out)


def now_state(phase: str, status: str, draft: bool | None) -> tuple[str, str]:
    if phase not in {k for k, _ in PHASES} and status not in TERMINAL_OK | TERMINAL_BAD:
        return "active", f"In progress, phase {phase!r} not recognised"
    if status == "no_change":
        return "done", "No changes needed"
    if status in TERMINAL_OK:
        return "done", "Delivered as a draft PR" if draft else "Delivered"
    if status in TERMINAL_BAD:
        return "failed", status.capitalize()
    if status == "interrupted":
        return "waiting", "Interrupted, awaiting recovery"
    if phase in WAITING_PHASES or status in WAITING_STATUSES:
        return "waiting", "Waiting on you"
    if status == "ready_for_pr":
        return "active", "Awaiting PR publication"
    return "active", "In progress"


def read_timeline(path: Path) -> list[tuple[str, str]]:
    """Lines of the form `- <ISO-8601 UTC> <text>`, oldest first in the file."""
    events = []
    if not path.exists():
        return events
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^-\s+(\S+)(?:\s+(.*?))?\s*$", line)
        if m:
            events.append((m.group(1), m.group(2) or ""))
    fallback = datetime.min.replace(tzinfo=UTC)
    events.sort(key=lambda e: parse_time(e[0]) or fallback)
    return events


def parse_time(stamp: str) -> datetime | None:
    if not stamp:
        return None
    try:
        if sys.version_info < (3, 11) and stamp.endswith("Z"):
            stamp = stamp[:-1] + "+00:00"
        dt = datetime.fromisoformat(stamp)
        return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
    except ValueError:
        pass
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%MZ"):
        try:
            return datetime.strptime(stamp, fmt).replace(tzinfo=UTC)
        except ValueError:
            continue
    return None


def fmt_time(stamp: str) -> str:
    """`10 Sep 10:40 UTC` on one line, the AEST time on the next."""
    dt = parse_time(stamp)
    if dt is None:
        return esc(stamp)
    local = dt.astimezone(LOCAL_TZ)
    return (
        f"{esc(dt.strftime('%d %b %H:%M'))} UTC"
        f"<small>{esc(local.strftime('%d %b %H:%M %Z'))}</small>"
    )


def elapsed(started: datetime | None, until: datetime | None) -> str:
    if not started or not until:
        return ""
    minutes = max(0, int((until - started).total_seconds() // 60))
    return f"{minutes // 60}h {minutes % 60:02d}m"


def fmt_updated(dt: datetime) -> str:
    local = dt.astimezone(LOCAL_TZ)
    return f"{dt.strftime('%Y-%m-%d %H:%M')} UTC, {local.strftime('%H:%M %Z')}"


def read_decisions(brief: Path) -> list[str]:
    """The Constraints section of plan/brief.md, as list items."""
    if not brief.exists():
        return []
    text = brief.read_text(encoding="utf-8")
    m = re.search(
        r"^## Constraints\s*$(.*?)(?=^## |\Z)", text, re.DOTALL | re.MULTILINE
    )
    if not m:
        return []
    items = []
    for line in m.group(1).splitlines():
        line = line.strip()
        if line.startswith(("- ", "* ")):
            items.append(line[2:].strip())
        elif line and not line.startswith("#") and not items:
            items.append(line)
    return items


def first_paragraph(path: Path, heading: str) -> str:
    """The first paragraph under `## <heading>` in a Markdown file, or an empty string."""
    if not path.exists():
        return ""
    m = re.search(
        r"^## " + re.escape(heading) + r"\s*$(.*?)(?=^## |\Z)",
        path.read_text(encoding="utf-8"),
        re.DOTALL | re.MULTILINE,
    )
    if not m:
        return ""
    para = []
    for line in m.group(1).splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            para.append(re.sub(r"^[-*]\s+", "", line) if not para else line)
        elif para:
            break
    return " ".join(para)


def read_title(brief: Path, fallback: str) -> str:
    if brief.exists():
        m = re.search(
            r"^# Brief:\s*(.+)$", brief.read_text(encoding="utf-8"), re.MULTILINE
        )
        if m:
            return m.group(1).strip()
    return fallback


def stat(value: object, label: str) -> str:
    return f'<div class="stat"><b>{esc(value)}</b><span>{esc(label)}</span></div>'


def task_rows(tasks: list[Record]) -> str:
    rows = []
    for t in sorted(
        tasks, key=lambda t: (len(str(t.get("seq") or "")), str(t.get("seq") or ""))
    ):
        status = t.get("status") or "pending"
        cls = {
            "merged": "done",
            "no_change": "done",
            "completed": "active",
            "dispatched": "active",
            "integrated": "active",
            "failed": "failed",
            "ready": "waiting",
        }.get(status, "pending")
        if t.get("kind") == "fix":
            origin = f"fix · {t.get('origin_phase', '')}"
            if t.get("origin_round"):
                origin += f" r{t['origin_round']}"
        else:
            origin = "build"
        routing: list[str] = []
        for field in ("model", "effort"):
            observed = t.get(f"observed_{field}")
            requested = t.get(f"requested_{field}") or t.get(field)
            if observed:
                routing.append(str(observed))
            elif requested:
                routing.append(f"{requested} (requested)")
        builder = " · ".join(routing)
        retries = []
        if t.get("recovery_retries"):
            retries.append(f"operational retries: {t['recovery_retries']}")
        if (t.get("worker_attempt") or 1) > 1:
            retries.append("replacement worker")
        if t.get("verify_fix_cycles"):
            retries.append(
                f"{t['verify_fix_cycles']} fix cycle"
                + ("s" if t["verify_fix_cycles"] != 1 else "")
            )
        if t.get("integration_fix_waves"):
            retries.append(f"integration waves: {t['integration_fix_waves']}")
        rows.append(
            "<tr>"
            f'<td class="mono">{esc(t.get("seq"))}</td>'
            f"<td><strong>{esc(t.get('slug'))}</strong></td>"
            f"<td>{esc(origin)}</td>"
            f"<td>{esc(builder)}</td>"
            f'<td><span class="pill {cls}">{esc(status)}</span></td>'
            f'<td class="muted">{esc(", ".join(retries))}</td>'
            f'<td class="mono">{esc(short(t.get("merge_commit")))}</td>'
            "</tr>"
        )
    return (
        "".join(rows)
        or '<tr><td colspan="7" class="muted">No tasks registered yet.</td></tr>'
    )


def counts(d: object, order: tuple[str, ...]) -> str:
    """`1 high, 3 medium` from a severity dict, or `no findings`."""
    if not isinstance(d, dict):
        return ""
    parts = [f"{d[k]} {k}" for k in order if d.get(k)]
    return ", ".join(parts) if parts else "no findings"


def with_counts(text: str, c: str | None) -> str:
    return f"{text} · {c}" if c else text


REVIEWERS = 2


def report_count(reports: list[str] | None) -> int:
    """A reviewer has one stable report path per round, including retries."""
    return len(
        {path for path in reports or [] if isinstance(path, str) and path.strip()}
    )


def security_coverage(rounds: list[Record]) -> str:
    selected = [r for r in rounds if r.get("security_lenses_run", True)]
    if not selected:
        return "—"
    received = sum(report_count(r.get("security_reviewer_reports")) for r in selected)
    return f"{received}/{REVIEWERS * len(selected)}"


def panel_result(
    received: int, closed: bool, expected: int = REVIEWERS
) -> tuple[str, str]:
    if received == expected:
        return "complete", "done"
    if not closed:
        return "in progress", "active"
    return ("partial" if received else "no reports"), "failed"


def review_rows(manifest: Record) -> str:
    """Show reviewer coverage independently of findings and workflow decisions."""
    rows = []
    finished = manifest.get("status") in TERMINAL_OK | TERMINAL_BAD | {"ready_for_pr"}
    plan = manifest.get("plan_review") or {}
    critiques = plan.get("rounds") or []
    for index, crit in enumerate(critiques, 1):
        received = report_count(crit.get("critique_reports"))
        triaged = bool(crit.get("output"))
        closed = (
            triaged
            or index < len(critiques)
            or finished
            or bool(plan.get("stop_reason"))
        )
        expected = crit.get(
            "expected_critics", 1 if manifest.get("schema_version", 1) >= 6 else 2
        )
        result, cls = panel_result(received, closed, expected)
        if not closed and received == expected:
            result, cls = "in triage", "active"
        if triaged and received:
            result = with_counts(
                result,
                counts(crit.get("accepted_findings"), ("blocking", "risky", "note")),
            )
        if crit.get("missing_lenses"):
            result += " · missing " + ", ".join(crit["missing_lenses"])
        rows.append(
            (
                f"Plan critique r{crit.get('round', index)}",
                short(crit.get("start_head")),
                f"{received}/{expected}",
                "",
                result,
                cls,
            )
        )
    bv = manifest.get("browser_verification") or {}
    rounds = manifest.get("review_rounds") or []
    for index, r in enumerate(rounds, 1):
        n = r.get("round", index)
        head = short(r.get("start_head"))
        af = r.get("accepted_findings") or {}
        triaged = bool(
            r.get("review_path") or r.get("stop_reason") or r.get("severe_fix_merged")
        )
        closed = (
            triaged
            or index < len(rounds)
            or finished
            or manifest.get("code_review_complete")
        )
        for kind in ("code", "security"):
            stage = with_counts(f"{kind.title()} review r{n}", r.get("scope"))
            if kind == "security" and not r.get("security_lenses_run", True):
                reason = with_counts("skipped", r.get("security_skip_reason"))
                rows.append((stage, head, "—", "", reason, "pending"))
                continue
            received = report_count(r.get(f"{kind}_reviewer_reports"))
            result, cls = panel_result(received, bool(closed))
            findings = af.get(kind) or {}
            if received and triaged:
                result = with_counts(
                    result, counts(af.get(kind), ("critical", "high", "medium"))
                )
                if findings.get("critical") or findings.get("high"):
                    cls = "failed"
            if kind == "code":
                result = with_counts(result, r.get("stop_reason"))
                result = with_counts(result, r.get("review_reason"))
            waves = r.get("fix_waves", "") if kind == "code" else ""
            if kind == "code" and "problems" in manifest:
                waves = sum(
                    1
                    for items in manifest["problems"].values()
                    for a in items
                    if a["phase"] == "code_review" and a["round"] == n
                )
            rows.append((stage, head, f"{received}/{REVIEWERS}", waves, result, cls))
        if str(n) == "1" and bv.get("policy") == "run":
            result = r.get("browser_result") or bv.get("result")
            cls = {"passed": "done", "failed": "failed", "not verified": "pending"}.get(
                result, "active"
            )
            bcount = af.get("browser")
            rows.append(
                (
                    f"Browser verification r{n}",
                    head,
                    "—",
                    "",
                    with_counts(
                        result or "in progress",
                        f"{bcount} finding" + ("s" if bcount != 1 else "")
                        if bcount
                        else "",
                    ),
                    cls,
                )
            )
        elif str(n) == "1" and bv.get("policy") == "not_needed":
            rows.append(
                (f"Browser verification r{n}", head, "—", "", "not needed", "pending")
            )
    qa = manifest.get("qa") or {}
    if qa.get("status") not in (None, "pending") or qa.get("head"):
        status = qa.get("status") or "pending"
        verdict = qa.get("verdict")
        received = qa.get("dispatch_status") == "completed" or status == "completed"
        coverage = "—" if status == "skipped" else ("1/1" if received else "0/1")
        text = with_counts(verdict or status, qa.get("reason"))
        cls = {"completed": "done", "not_verified": "failed", "skipped": "pending"}.get(
            status, "active"
        )
        if verdict in {"INCOMPLETE", "FAIL", "NEEDS WORK"}:
            cls = "failed"
        rows.append(
            (
                "Adversarial QA",
                short(qa.get("head")),
                coverage,
                qa.get(
                    "fix_waves",
                    sum(
                        1
                        for items in manifest.get("problems", {}).values()
                        for a in items
                        if a["phase"] == "qa"
                    ),
                ),
                with_counts(
                    text,
                    counts(qa.get("accepted_findings"), ("critical", "high", "medium"))
                    if status == "completed" and verdict != "INCOMPLETE"
                    else "",
                ),
                cls,
            )
        )
    html_rows = "".join(
        f'<tr><td>{esc(stage)}</td><td class="mono">{esc(head)}</td>'
        f"<td>{esc(coverage)}</td><td>{esc(waves)}</td>"
        f'<td><span class="pill {cls}">{esc(text)}</span></td></tr>'
        for stage, head, coverage, waves, text, cls in rows
    )
    return html_rows or '<tr><td colspan="5" class="muted">No reviews yet.</td></tr>'


def valid_receipt(root: Path, state: Record, receipt: Record) -> bool:
    if state.get("schema_version", 1) < 7:
        return True
    parent = state.get("implementation_head")
    if not parent or receipt.get("implementation_head") != parent:
        return False
    try:
        result = subprocess.run(
            ["git", "rev-list", "--parents", "-1", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return False
    return result.returncode == 0 and result.stdout.split() == [receipt["head"], parent]


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[1].startswith("--"):
        print(__doc__, file=sys.stderr)
        return 2
    rundir = Path(argv[1]).resolve()
    manifest = load_manifest(rundir)
    legacy = manifest.get("schema_version", 1) < 3
    artifacts = manifest.get("artifacts") or {}
    brief = rundir / artifacts.get("brief", "plan/brief.md")
    plan = rundir / artifacts.get("plan", "plan/plan.md")
    events = read_timeline(rundir / "timeline.md")

    page_text = manifest.get("run_page") or {}
    phase = manifest.get("phase", "setup")
    status = manifest.get("status", "active")
    pr_url = manifest.get("pr_url")
    receipt = rundir / "scratch" / "publication.json"
    if status == "ready_for_pr" and receipt.is_file():
        try:
            publication = json.loads(receipt.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            publication = None
        if (
            isinstance(publication, dict)
            and publication.get("head")
            and valid_receipt(rundir, manifest, publication)
        ):
            pr_url = publication.get("pr_url")
            if isinstance(pr_url, str) and pr_url.startswith("https://"):
                status = "pr"
    phases = PHASES
    if legacy and not manifest.get("plan_gate", True):
        phases = [p for p in phases if p[0] != "plan_gate"]
    cls, state = now_state(phase, status, manifest.get("pr_draft"))
    now_html = "<p>" + esc(events[-1][1] if events else "Run started.") + "</p>"
    if status in TERMINAL_OK | TERMINAL_BAD:
        outcome = page_text.get("outcome") or first_paragraph(
            rundir / "summary.md", "Outcome"
        )
        if outcome:
            if len(outcome) > 512:
                outcome = outcome[:511].rstrip() + "…"
            if status != "no_change":
                state = "What was built" if status == "pr" else "Outcome"
            now_html = "<p>" + esc(outcome) + "</p>"

    tasks = manifest.get("tasks") or []
    build = [t for t in tasks if t.get("kind") != "fix"]
    fixes = [t for t in tasks if t.get("kind") == "fix"]
    verified = sum(t.get("status") in {"merged", "no_change"} for t in build)
    pr = manifest.get("plan_review") or {}
    rounds = manifest.get("review_rounds") or []
    qa = manifest.get("qa") or {}
    wt = manifest.get("integration_worktree") or {}
    ver = manifest.get("verification") or {}
    problems = manifest.get("problems", {})

    stats = "".join(
        [
            stat(f"{verified}/{len(build)}", "build tasks verified"),
            stat(str(len(fixes)), "fix tasks"),
            stat(
                f"{len(rounds)}/{manifest.get('code_review_cap', '?')}",
                "review rounds used"
                + (
                    f" · {rounds[-1].get('stop_reason')}"
                    if rounds and rounds[-1].get("stop_reason")
                    else ""
                ),
            ),
            stat(
                security_coverage(rounds),
                "security reviewer reports received",
            ),
            stat(
                str(qa.get("verdict") or qa.get("status", "pending")),
                f"adversarial QA · policy {manifest.get('qa_policy', 'pending')}",
            ),
        ]
    )

    started = parse_time(manifest.get("started_at") or "")
    last_event = parse_time(events[-1][0]) if events else None
    if status in TERMINAL_OK | TERMINAL_BAD:
        ended = last_event or started
    else:
        ended = max(t for t in (datetime.now(UTC), last_event) if t)
    started_text = ""
    if started:
        started_text = (
            f"{esc(started.strftime('%d %b %H:%M'))} UTC, "
            f"{esc(started.astimezone(LOCAL_TZ).strftime('%H:%M %Z'))} · "
            f"{esc(elapsed(started, ended))} "
            + ("total" if status in TERMINAL_OK | TERMINAL_BAD else "so far")
        )
    plan_state = pr.get("stop_reason")
    if not plan_state:
        plan_state = (
            "unfinished"
            if status in TERMINAL_BAD
            else "in progress"
            if pr.get("rounds")
            else "pending"
        )
    details = "".join(
        f"<dt>{esc(k)}</dt><dd>{v}</dd>"
        for k, v in [
            ("Source", esc(manifest.get("source") or "ad-hoc")),
            ("Plan critique", esc(plan_state)),
            ("Started", started_text or "unknown"),
            (
                "Target",
                (
                    f'<span class="mono">{esc(manifest.get("base_ref"))}</span> at '
                    f'<span class="mono">{esc(short(manifest.get("base_sha")))}</span>'
                ),
            ),
            (
                "Start ref",
                f'<span class="mono">{esc(manifest.get("start_ref") or "none")}</span>',
            ),
            (
                "Worktree",
                (
                    f"{esc(wt.get('origin', 'created'))} · "
                    f'<span class="mono">{esc(wt.get("branch"))}</span> · '
                    f'<span class="mono">{esc(wt.get("path"))}</span>'
                ),
            ),
            (
                "Tiers",
                (
                    f"plan review {esc(manifest.get('plan_review_tier'))} · "
                    f"run complexity {esc(manifest.get('run_complexity'))}"
                ),
            ),
            (
                "Corrections" if "problems" in manifest else "Fix waves",
                (
                    f"{sum(len(v) for v in problems.values())} attempts, {len(problems)} problems"
                    if "problems" in manifest
                    else f"verification {esc(ver.get('fix_waves') or 0)} · "
                    f"post-review {esc(ver.get('post_review_fix_waves') or 0)} · "
                    f"QA {esc(qa.get('fix_waves') or 0)}"
                ),
            ),
        ]
    )

    title = page_text.get("title") or manifest.get("run_name", "Orca run")
    goal = page_text.get("goal") or ""
    decisions = page_text.get("constraints") or []
    if legacy and brief.suffix == ".md":
        title = page_text.get("title") or read_title(brief, title)
        goal = goal or first_paragraph(brief, "Goal")
        if "constraints" not in page_text:
            decisions = read_decisions(brief)
    if legacy and not goal and plan.suffix == ".md":
        goal = first_paragraph(plan, "Overview")
    if len(goal) > 512:
        goal = goal[:511].rstrip() + "…"
    goal_html = (
        f'<p class="goal"><span class="eyebrow">Goal</span>{esc(goal)}</p>'
        if goal
        else ""
    )
    decisions_html = (
        "<ul>" + "".join(f"<li>{esc(d)}</li>" for d in decisions) + "</ul>"
        if decisions
        else '<p class="muted">None recorded yet. '
        "Decisions appear here once the brief is approved.</p>"
    )

    timeline_html = (
        "".join(
            f"<li><time>{fmt_time(ts)}</time><p>{esc(text)}</p></li>"
            for ts, text in reversed(events)
        )
        or '<li><time></time><p class="muted">No events yet.</p></li>'
    )

    pr_link = (
        f' · <a href="{esc(pr_url)}">PR</a>'
        if status == "pr" and isinstance(pr_url, str) and pr_url.startswith("https://")
        else ""
    )

    values = {
        "title": esc(title),
        "run_name": esc(manifest.get("run_name")),
        "base": esc(manifest.get("base_ref"))
        + " @ "
        + esc(short(manifest.get("base_sha"))),
        "updated": esc(fmt_updated(datetime.now(UTC))),
        "pr_link": pr_link,
        "goal": goal_html,
        "rail": rail(phase, status, phases),
        "now_class": cls,
        "now_state": esc(state),
        "now": now_html,
        "stats": stats,
        "details": details,
        "tasks": task_rows(tasks),
        "reviews": review_rows(manifest),
        "decisions": decisions_html,
        "timeline": timeline_html,
    }
    page = re.sub(
        r"\{\{(\w+)\}\}",
        lambda m: values.get(m.group(1), m.group(0)),
        TEMPLATE.read_text(encoding="utf-8"),
    )

    out = rundir / "run-page.html"
    tmp = out.with_suffix(".html.tmp")
    tmp.write_text(page, encoding="utf-8")
    os.replace(tmp, out)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

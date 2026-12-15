# Run state

`<RUNDIR>/run-state.json` is the durable manifest for one `/orca-implement` run. It records
coordinator decisions, Orca resource ownership, task progress, review progress, and cleanup.

Update it after each state transition and before the next Orca mutation until Phase 9
freezes the delivery snapshot. Keep subsequent publication evidence local.

## Run phases

| Phase | Enter when |
|---|---|
| `setup` | Phase 0 initialises the manifest |
| `scout` | Phase 1 starts |
| `understanding` | Phase 2 starts |
| `plan` | Phase 3 starts |
| `plan_gate` | Phase 4 starts for mandatory human approval of the final plan |
| `build` | Phase 5 starts |
| `verification` | Phase 6 starts |
| `code_review` | Phase 7 starts |
| `qa` | Phase 8 starts, including a policy skip |
| `pr` | Phase 9 starts |

Set `phase` before starting that phase's work.

Fix tasks do not change the phase. A review fix remains in `code_review`; a QA fix remains in `qa`.

On failure or blockage, preserve the phase where the run stopped. Use `status` to record the
outcome.

## Run statuses

| Status | Meaning |
|---|---|
| `active` | The pipeline is still running, including while it awaits workers |
| `awaiting_input` | The brief or plan awaits human review |
| `interrupted` | Essential work stopped. Reconcile and resume once the blocker clears |
| `ready_for_pr` | Snapshot prepared. Verify publication separately |
| `pr` | Legacy terminal status for an open PR |
| `no_change` | Approved outcome verified, no branch changes to deliver. Local record only |
| `failed` | Setup failed or there is nothing to deliver and the outcome is unmet or unverified |
| `blocked` | The human rejected the brief or cancelled the run |

`pr`, `no_change`, `failed` and `blocked` are terminal. Resume `awaiting_input` at the outstanding
decision. Resume `ready_for_pr` only to reconcile delivery and complete outstanding publication.

Do not use `shipped`. The pipeline does not observe merge or deployment.

## Policy values

### Tiers

These fields accept `pending`, `low`, `medium`, `high`, or `xhigh`:

- `plan_review_tier`;
- `run_complexity`.

### Caps

`code_review_cap` accepts `pending`, `1`, `2`, `3`, or `5`.

### QA policy

`qa_policy` accepts:

- `pending`;
- `skip`;
- `run`.

Read final caps and QA policy from `references/routing.md`.

Match the approved policy initially. Store effective increases here and record the evidence
in `deviations`. Preserve the approved plan and all rounds already used.

## Base and start refs

`base_ref` names the selected PR target. `start_ref` identifies the branch inherited
by this run, or null when starting from the default target. Pin both SHAs at setup.

- `start_sha` is the integration HEAD before this run's first change.
- `base_sha` is the merge base of the selected target and that starting commit for
  a personal starting branch. Otherwise it equals `start_sha`.

Review the full branch from `base_sha`. Use `start_sha` for run-only scope checks and
simplification. Never refresh either value from moving refs on resume.
`integration_worktree.origin` is `created` or `adopted`.

## Build-task statuses

Build and fix tasks use:

| Status | Meaning |
|---|---|
| `pending` | Waiting for a dependency to pass verification and finalisation |
| `ready` | Every dependency is `merged` or `no_change` |
| `dispatched` | An active dispatch owns the task |
| `completed` | Worker reported success. Verification is pending |
| `integrated` | On the branch, integration verification outstanding |
| `merged` | Integration verification passed |
| `no_change` | Outcome verified at integration HEAD without a merge |
| `failed` | The task cannot continue |

Allowed transitions:

```text
pending -> ready
ready -> dispatched
dispatched -> completed
completed -> integrated  record merge_commit now
integrated -> merged
integrated -> failed     keep merge_commit and disclose remaining effects
completed -> no_change
completed -> dispatched  follow-up fix cycle
dispatched -> ready      confirmed recovery before reassignment
pending -> failed        dependency failed
ready -> failed
dispatched -> failed
completed -> failed
```

`merged`, `no_change` and `failed` are terminal task states.

Use the manifest for readiness. Orca may complete a Task before the coordinator verifies its
outcome.

A replacement can change the active task, dispatch, and worker identities while the pipeline task
remains `dispatched`. Preserve the original pipeline identity and dependency edges.

## Phase-dispatch statuses

Scout, fact-check, planner, critic, acceptance-check, browser-verification, reviewer, and
security-reviewer dispatch records, and `qa.dispatch_status`, use:

- `pending`;
- `dispatched`;
- `completed`;
- `failed`;
- `superseded`.

A completed phase dispatch requires a successful outcome and its designated report from the active
attempt to exist and be non-empty. Record a QA policy skip in the QA record, not as a fake dispatch.

## Initial manifest

Use `scripts/run_state.py` for manifest writes. The [template](templates/run-state.json)
defines schema 7 defaults. Prepare an input JSON object with `orca_run_id`, `source`,
`base_ref`, `start_ref` (null if absent), `base_sha`, `start_sha`, `integration_worktree`
(`id`, absolute `path`, `branch`, `origin`) and optional `terminals` (startup terminal
records owned by this run). Use the IDs from creation receipts.

```bash
python3 "$SCRIPTS/run_state.py" init "$RUNDIR" --input "$INPUT"
python3 "$SCRIPTS/run_state.py" phase "$RUNDIR" build
python3 "$SCRIPTS/run_state.py" update "$RUNDIR" --input "$PATCH" --event "Registered tasks"
python3 "$SCRIPTS/run_state.py" task "$RUNDIR" "$TASK_ID" --input "$FIELDS"
python3 "$SCRIPTS/run_state.py" evidence "$RUNDIR" --input "$CHECK"
python3 "$SCRIPTS/run_state.py" incident "$RUNDIR" --input "$INCIDENT"
python3 "$SCRIPTS/run_state.py" fix "$RUNDIR" --input "$CORRECTION"
python3 "$SCRIPTS/run_state.py" resume "$RUNDIR"
```

Only the coordinator writes state. Use small JSON objects. `update` merges supplied
fields into the latest manifest. Add or update tasks and phase records by `task_id`,
rounds by `round` and resources by their recorded handles or IDs. History lists append
new entries. Cleanup lists and `delivery_assets` replace their prior selection.
`task` takes a stable pipeline task ID and just the changed fields. For example, record
`{"status":"integrated","merge_commit":"<full SHA>"}` before integration checks.

Register the task's identity, role, requested model and effort, worktree and dependencies
from real receipts. Record shared project commands and project rules once in `tooling`.
Use `coordinator_commits` for direct corrections and `deviations` for significant
implementation changes. Record current check gaps in `verification.remaining` as a
mapping from check ID to reason, clearing resolved entries with null.

Use `fix` with `{"id":"F-2","approach":"..."}` before attempting a correction, then
`{"id":"F-2","outcome":"...","evidence":"..."}` when verified or unsuccessful. The
`problems` ledger allows three corrections per cause across all phases. Resume an
unfinished correction before starting another. Preserve distinct operational retry counts.

Each change increments `revision`, appends a short timeline event and refreshes the page.
Use `--event` for a meaningful sanitised description. On stale state reload and reconcile,
especially any Orca effects. `show` prints the current manifest. `resume` summarises it
and checks approval receipts and local Git HEAD. Consult the relevant evidence and
live Orca state for decisions.

### Assignment history

For tasks, phase dispatches and QA record `requested_model` and `requested_effort` at launch.
Record `observed_model` and `observed_effort` only from reliable evidence. Unknowns stay null.
Before replacing an attempt, append its identities, routing, outcome, evidence and recovery
reason to `attempts`. Clear stale observations. Record `recovery_retries` per assignment
(0–3 after initial dispatch), preserving it across restarts. Correcting an omitted handoff
costs no retry. Track corrections in `problems` separately.

For each worker implementation or fix commit record `contributors` entries on its task with
`commit`,
`dispatch_id` and `observed_model`. Preserve earlier contributions across follow-ups. Record
coordinator contributions in `coordinator_commits` with a null dispatch ID.

## Build-task record

Each entry in `tasks` contains:

```json
{
  "seq": "<SEQ>",
  "slug": "<SLUG>",
  "kind": "build",
  "origin_phase": "build",
  "origin_round": null,
  "task_id": "<TASK_ID>",
  "active_task_id": "<TASK_ID>",
  "follow_up_task_ids": [],
  "worker_handle": null,
  "dependency_task_ids": [],
  "worktree_id": null,
  "worktree_path": null,
  "branch": null,
  "starting_commit": null,
  "output_dir": null,
  "merge_commit": null,
  "terminal_handle": null,
  "terminal_title": null,
  "contributors": [],
  "requested_model": null,
  "requested_effort": null,
  "observed_model": null,
  "observed_effort": null,
  "recovery_retries": 0,
  "attempts": [],
  "active_dispatch_id": null,
  "superseded_dispatch_ids": [],
  "handoff": null,
  "problem_ids": [],
  "agent_task_path": null,
  "report_path": null,
  "status": "ready"
}
```

A task starts `ready` when it has no dependencies or all its dependencies are `merged` or
`no_change`.
Otherwise it starts `pending`.

Keep `task_id`, `dependency_task_ids`, and membership in `build_owned_task_ids` stable for the
pipeline task. Record the current Orca Task in `active_task_id`. Retain every different Task id
returned for this pipeline task in `follow_up_task_ids`, including replacement work when Orca
requires a new Task. Correlate messages with `active_task_id` and `active_dispatch_id`.

Before replacing `active_dispatch_id`, retain its previous value in `superseded_dispatch_ids`.
Reconcile any failure or resource state from an older attempt without treating its report as the
current attempt's result. A failed attempt does not by itself make the pipeline task permanently
`failed` while an authorised recovery or follow-up remains.

Record the worker handle Orca returns. Fill terminal fields only when Orca identifies a terminal.
Use Orca Orchestration to recover worker identity after a restart. Treat terminal titles as
metadata, not proof of identity or ownership.

A fix task uses `"kind": "fix"` and records the phase and round that produced it.
The simplify task records `origin_phase` as `simplify` and `origin_round` as null.

Record `handoff` for operational delivery separately from task verification.
Associate follow-up work with existing `problem_ids`. Keep earlier attempts and
their outcomes when moving between workers.

Record the worker's assigned directory in `output_dir` and the collected report's canonical
path in `report_path` for both builders and QA.

Fill resource, routing, dispatch, and artifact fields when those values become known. Never derive
them later from names. Record `merge_commit` at integration and preserve it on failure. Leave
it null when no merge occurred.

## Phase-dispatch record

Append one record to the relevant `phase_dispatches` group per assignment. Start at
`pending` with an actual Task ID. Let the dispatcher record the returned identities.

```json
{
  "role": "<ROLE>",
  "round": null,
  "start_head": null,
  "task_id": "<TASK_ID>",
  "active_task_id": "<TASK_ID>",
  "follow_up_task_ids": [],
  "worker_handle": null,
  "terminal_handle": null,
  "terminal_title": null,
  "requested_model": "<MODEL>",
  "requested_effort": "<EFFORT>",
  "observed_model": null,
  "observed_effort": null,
  "recovery_retries": 0,
  "attempts": [],
  "active_dispatch_id": null,
  "handoff": null,
  "superseded_dispatch_ids": [],
  "report_path": "<ABSOLUTE_PATH>",
  "status": "pending"
}
```

Use `round` for critic and reviewer rounds. Leave it `null` for unrounded roles. Record a fact
check's `role` as `plan-fact-check-<CHECK>`, an acceptance check's `role` as
`acceptance-check-<PASS>`, and a browser verification's `role` as `browser-verification-<PASS>`.

Use the build-task record's identity rules for active tasks, follow-ups, superseded dispatches, and
terminal metadata. Preserve each role and round's report path across its permitted recovery.

For a worker in `<WT>`, save the collection baseline `<H>` as `start_head` before dispatch.
Use the same baseline for every worker and retry in one collection batch.
Preserve it when the coordinator resumes.
Leave `start_head` null for workers outside `<WT>`.

## Artefacts and approvals

`artifacts` holds run-relative paths. Resolve worker `<BRIEF_PATH>` and `<PLAN_PATH>` to absolute
paths from these fields rather than assuming a filename. New or revised human documents use HTML.
Keep authoring templates, task packets, reports, and summaries in Markdown.

`approvals.brief` and `approvals.plan` are null until the human approves the exact document and its
referenced assets. Each receipt has this shape:

```json
{
  "path": "plan/plan.html",
  "document_sha256": "<SHA256>",
  "assets": [
    {"path": "plan/assets/design.png", "sha256": "<SHA256>"}
  ],
  "approved_at": "<ISO_8601_UTC>",
  "review": {
    "method": "<mapped skill name or conversation>",
    "identity": "<returned session or review identity, or explicit approval message reference>",
    "evidence_path": "<review receipt path or null>"
  },
  "brief_receipt_sha256": "<SHA256 of the approved brief receipt, or null for brief approval>"
}
```

Use `capture` before each human review and `record` only after confirming actual human
approval of that exact revision. For critique digests use `snapshot` without changing
the pending capture. Use `brief` or `plan` for the role.

```bash
python3 "$SCRIPTS/approvals.py" capture "$RUNDIR" brief --assets "$EXTRA"
python3 "$SCRIPTS/approvals.py" record "$RUNDIR" brief --review "$REVIEW"
python3 "$SCRIPTS/approvals.py" capture "$RUNDIR" plan
python3 "$SCRIPTS/approvals.py" record "$RUNDIR" plan --review "$REVIEW"
python3 "$SCRIPTS/approvals.py" verify "$RUNDIR" plan
```

Inspect the discovered inventory. The helper follows common local links in HTML,
Markdown, SVG and CSS. Supply additional dependencies with `--assets` as a JSON array
of run-relative `plan/assets/` paths. Include linked designs and indirect assets the
scanner misses. Keep external references immutable with provenance. Use the `review`
object shown above as the input file, including the actual approval identity. Record
explicit acceptance of missing critic coverage in the review evidence.

`record` compares current bytes against the capture and binds the plan to the approved
brief receipt. Verifying the plan also verifies the brief. During human review only,
archive approved bytes and assets under `scratch/history/` before a revision. Run
`approvals.py invalidate "$RUNDIR" brief --reason "..."` to archive the receipt and
clear dependent plan approval too. Use `plan` for a plan-only revision.

Confirm both receipts before building, fixing or resuming. After approval keep documents
immutable. Explain changes to execution in the run record. Recover unexpected changes
from trusted approved copies or interrupt if approval cannot be established.

## Reviewer reports

For plan critique, code and security reviews, store only the accepted report path for each distinct
reviewer in the corresponding reports array. Each reviewer has a stable path per round.
Exclude superseded reports. Record missing roles in `missing_lenses` after retries.

## Plan-review record

Each entry in `plan_review.rounds` contains:

```json
{
  "round": 1,
  "start_head": "<SHA>",
  "trigger": "<initial plan or reason for revision>",
  "snapshot_path": "scratch/plan-pre-critique-r1.html",
  "input": {"document_sha256": "<SHA256>", "assets": []},
  "output": {"document_sha256": "<SHA256>", "assets": []},
  "expected_critics": 1,
  "critique_reports": [],
  "accepted_findings": {"blocking": 0, "risky": 0, "note": 0},
  "missing_lenses": [],
  "plan_changed": false,
  "material_change": false,
  "change_reason": null
}
```

Set `accepted_findings` at triage to counts by severity and `missing_lenses` when recovery
is exhausted. Record whether features, approach, proposed fixes, contracts, scope, or safety
assumptions changed materially, with the reason. Count fact-check corrections in that assessment.
Use the approval asset-inventory shape for input and output, hashing the actual plan dependencies.
Set output only after triage and fact-checking finish. Compare digests on resume to identify an
unfinished or subsequently changed revision. A snapshot in `scratch/` retains the plan's original
asset-resolution base under `plan/`; resolve asset paths from the actual plan, not the snapshot.

`rounds_run` counts collected rounds across the run, not just the current revision. Continue with
one critic whenever material changes require it, including fixes to the critic's findings.
Record `critique complete` or `critic unavailable`. Resolve repeated disagreements using
the evidence and include the reasoning at the plan gate. Preserve earlier dispositions,
including legacy stop reasons, on resume.

## Verification record

Track corrections by problem ID, independent of the phase that found them.

Append each check to `verification.evidence` with this shape:

```json
{
  "head": "<code HEAD at the check>",
  "dirty": false,
  "scope": ["AC-1", "C-1"],
  "check": "<command or inspection performed>",
  "result": "<passed, failed, or not verified>",
  "evidence_path": "<report or screenshot path>",
  "recorded_at": "<ISO_8601_UTC>"
}
```

Record implementation HEAD independently of the final artefact commit. If implementation files
were dirty, record `dirty=true` with the patch or tree digest identifying the checked contents.
Unverified behaviour needs its reason in the evidence. Carry scoped evidence forward only when its
inputs are unaffected, retaining its original code revision. Use review-round `start_head` for code
actually reviewed. Do not relabel old results as proof of a newer revision. Summarise differences
between approved, delivered, reviewed, and verified revisions in the final human review.

`run_page.title`, `goal`, `outcome`, and `constraints` supply status-page display data independently
of document layout. Set title, goal and the human-readable constraint list when approving the brief.
Keep goal and outcome under 512 characters. Set outcome at delivery readiness, local
completion or abort to explain what the change
delivers or what failed. The status page is not an approval interface.

`browser_verification.policy` accepts `pending`, `run`, or `not_needed`. Set it in Phase 6.
`browser_verification.result` accepts `null`, `passed`, `failed`, or `not verified`, recorded from
the round 1 browser report or the latest scoped rerun.

## Review-round record

Each entry in `review_rounds` contains:

```json
{
  "round": 1,
  "start_head": "<SHA>",
  "scope": "full",
  "prior_head": null,
  "focus": "whole branch",
  "review_again": null,
  "review_reason": null,
  "code_reviewer_reports": [],
  "security_reviewer_reports": [],
  "missing_lenses": [],
  "security_lenses_run": true,
  "security_skip_reason": null,
  "browser_result": null,
  "review_path": null,
  "severe_fix_merged": false,
  "accepted_findings": {
    "code": {"critical": 0, "high": 0, "medium": 0},
    "security": {"critical": 0, "high": 0, "medium": 0},
    "browser": 0
  },
  "stop_reason": null
}
```

Set `accepted_findings` at triage to the counts of findings you accepted, by source and severity; a
browser failure counts once. Add a lens to `missing_lenses` after recovery fails. Set
`security_lenses_run=false` with `security_skip_reason` when `run_complexity` is `low`, or when the
Phase 7 security trigger does not fire for a later round. Set `browser_result` in round 1 only.
`stop_reason` accepts `no accepted fixes`, `no further review needed`, `cap reached`,
or `no code review`.

Set `review_fixes_applied=true` after any review
fix, Medium included, merges and passes verification. Only a Critical or High fix sets
`severe_fix_merged`.

Set `scope` to `full` or `focused`, `prior_head` to the last reviewed HEAD (null in round 1)
and `focus` to the changes and consequences to examine. Record `review_again` as a boolean
with `review_reason` after considering verified fixes, including verification and QA changes.
Use null `stop_reason` when continuing. Preserve previous decisions in the report.
Store round and QA `review_path` relative to the run directory.

Set `code_review_complete=true` only after the review loop and any required post-review verification
finish.

## QA record

`qa.status` accepts:

- `pending`;
- `skipped`;
- `completed`;
- `not_verified`.

For a policy skip update these fields in the existing QA record, preserving all other fields.

```json
{
  "status": "skipped",
  "reason": "run complexity policy"
}
```

For a QA run, record `head`, task, worktree, branch, worker identity, any terminal metadata,
dispatch,
report and review as each becomes known. Use the build-task identity rules, with
`qa.dispatch_id` as the active dispatch id. `qa.dispatch_status` uses the phase-dispatch
statuses and
tracks the worker dispatch separately from the QA outcome.

Set `completed` only after report collection, triage, accepted fixes, and required verification
finish.

Use `not_verified` when the worker fails or the required report is missing. Record the exact reason.
Set `qa.verdict` from the accepted report (`PASS`, `NEEDS WORK`, `FAIL` or `INCOMPLETE`).
Keep it separate from dispatch and triage status. Preserve the verdict and gaps in the
QA review, distinguish functional and security coverage and assess their materiality in Phase 9.

## Resource records

Worker resources are tracked by the active and superseded dispatch ids in build, phase, and QA
records. Use Orca Orchestration to inspect their live state and release or retain them.

For each run-owned browser page, append its `worktree_id`, `browserPageId`, run-owned
`profile_id` (null for a borrowed profile) and status to `resources.browser_pages`.
Track open and closed pages and profile cleanup, including after an interrupted worker.

Each terminal resource contains:

```json
{
  "handle": "<HANDLE>",
  "title": "<TITLE>",
  "role": "<ROLE>",
  "worktree_id": "<WORKTREE_ID>",
  "status": "open"
}
```

Terminal status accepts `open` or `closed`.

Each worktree resource contains:

```json
{
  "id": "<WORKTREE_ID>",
  "path": "<ABSOLUTE_PATH>",
  "branch": "<BRANCH>",
  "kind": "integration",
  "status": "active"
}
```

Worktree kind accepts:

- `integration`;
- `task`;
- `qa`.

Worktree status accepts:

- `active`;
- `removed`;
- `retained`.

At PR state, the integration worktree is `retained`. Remove task and QA worktrees only when cleanup
is confirmed safe. Retain any whose worker state or ownership is unresolved and mark cleanup
partial.

## Cleanup state

`cleanup.status` accepts:

- `pending`;
- `complete`;
- `partial`.

Set `complete` only when Orca Orchestration confirms no removable run-owned worker resources remain,
separately recorded terminals, browser pages and temporary profiles are released, and every
removable worktree is gone. The retained integration worktree does not make cleanup partial.

Record unresolved worker attempts in `remaining_dispatch_ids`, separate terminals in
`remaining_terminal_handles`, browser page or profile ids in `remaining_browser_ids`, and
retained task or QA worktrees in `remaining_worktree_ids`.
Retention or an unknown release result never means a resource closed.

## Decision record

Use `decisions` for human choices at intake or the two review gates. After approval
record a deferred choice in Remaining for the PR. Do not create a new approval gate.

```json
{
  "id": "D-1",
  "raised_at": "<ISO_8601_UTC>",
  "source": "<task title, phase, or review round>",
  "question": "<the question as presented>",
  "held_tasks": [],
  "answer": null,
  "answered_at": null
}
```

Keep `held_tasks` for older runs. Include the consequences of human answers in the
approved brief and plan.

## Resume earlier manifests

Leave completed historical runs unchanged. For an active older run, initialise missing `pr_draft`
and `decisions` to their initial values. Recover artefact paths from the actual run,
including existing `plan/brief.md` and `plan/plan.md`. Keep those paths until a document needs
revision, then write its HTML replacement and update `artifacts` and every affected task packet.

Initialise missing approval, history, and verification-evidence fields. Recover approval only when
existing receipts or explicit human approval identify the exact document and asset revision. If
that cannot be proved, return to the appropriate human gate before dispatching more build or fix
work. An old `plan_gate=false` never bypasses approval. Remove that boolean after reconciliation.
Populate run-page display fields from the actual brief once, rather than parsing arbitrary HTML.

When resuming a schema 1 manifest, reconcile its recorded task and dispatch ids through Orca
Orchestration before assigning more work. Initialise missing `active_task_id` from the reconciled
Task, missing follow-up and superseded-id lists as empty, and `remaining_dispatch_ids` as empty.
Recover worker handles from Orca state or receipts rather than copying a terminal title or guessing
a handle. Leave a missing worker handle null and inspect the recorded dispatch through Orca
Orchestration.
Keep terminal records as ownership evidence. If live state or history reveals a follow-up, record
its returned identities before continuing. Retain missing approval as null until the relevant gate.

For older active runs recover `start_sha` from original worktree creation or run history.
When the run started from the target, the pinned `base_sha` suffices. If inherited work cannot
be distinguished, resolve that uncertainty before run-only scope decisions. Preserve existing
history. Check for previously tracked local files before relying on ignore rules. Do not
publish private history or rewrite existing commits.

For pre-v5 runs, keep existing assignments and collect their reports at the paths originally
given. Use dedicated output directories for new workers. Initialise missing browser lists
as empty and recover QA verdicts from existing reports when available. Reconstruct integration
waves from task history where possible, separating them from Phase 6 without resetting
consumed attempts.

For pre-v7 active runs, use `python3 "$SCRIPTS/run_state.py" migrate "$RUNDIR"` to print
a candidate to standard output. Save it under `scratch/`, complete the reconciliation above
and use `python3 "$SCRIPTS/run_state.py" import "$RUNDIR" --input "$CANDIDATE"`.
Reconcile earlier fixes by cause in `problems` without resetting consumed allowances.
Recover integrated commits from Git even for failed tasks. Preserve earlier history.
Historical routing is requested unless independently observed.
Keep earlier two-critic rounds and their counts, decisions, approval receipts and evidence.
Use one critic for new rounds. Recover consumed operational retries from history before continuing.
Reconcile any old absolute `review_path` with the corresponding run-relative path under `review/`.
Never migrate terminal runs or a frozen delivery snapshot.

## PR state

Enter Phase 9 with `phase=pr` and `status=active`. For a verified `no_change` run, leave
`pr_draft` null, record the outcome and finish locally without a delivery snapshot.
For a branch with changes, leave `pr_draft` null until the coordinator
assesses the final evidence, then record the boolean decision and explain it in `summary.md`.
Record `implementation_head` as the implementation SHA and `delivery_assets` as the list
of additional redacted `plan/assets/` paths chosen for the final review.
After cleanup and before the artefact commit set `status=ready_for_pr`. This committed snapshot
describes readiness for publication. It makes no claim about the outcome on GitHub.

After verifying the PR, write only the local receipt `scratch/publication.json`:

```json
{
  "head": "<FINAL_COMMIT_SHA>",
  "implementation_head": "<IMPLEMENTATION_SHA>",
  "pr_url": "https://github.com/owner/repo/pull/123"
}
```

The renderer uses this receipt to display the published PR. On resume verify the actual PR
and head before relying on it. If publication failed, log the error in the local timeline
and leave the snapshot resumable. Keep the integration worktree until the human removes it.

## Failure and blocker state

On failure or blockage:

1. preserve the current `phase`;
2. set `status` to `failed` or `blocked`;
3. record failed tasks and cleanup results;
4. keep the integration worktree and run branch;
5. save the final manifest locally and render the run page without committing the run record.

## Recovery authority

The manifest owns resource identity and coordinator intent. Git and Orca own live execution facts.
Resume a run as SKILL.md describes.

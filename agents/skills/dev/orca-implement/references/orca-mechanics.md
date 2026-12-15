# Orca runtime mechanics

This file defines the integration policy for `/orca-implement`. Use Orca Orchestration to register
and manage supervised workers. Load the `orchestration` skill and follow its instructions for
assignment, messages, follow-ups, recovery, and cleanup. Use `orca-cli` for other Orca resources.

Phase instructions own workflow and verification. Shared rules below cover retries and ownership.
`references/routing.md` owns sandboxed launch commands. Orca Orchestration owns command syntax,
response fields, and worker lifecycle mechanics.

## 1.0 Record run ownership

1. Keep creation receipts until the manifest exists, then record resource identities as Orca
   returns them.
2. Use the manifest rather than deriving identifiers later.
3. After an Orca restart, recover worker identities through Orca Orchestration using the recorded
   run and dispatch ids. Treat terminal titles as metadata, not proof of identity or ownership.
4. Act only on resources owned by this run, as shown by the manifest or early setup receipts.

## 2.0 Use Orca Orchestration

Use the installed `orchestration` guide for workers and `orca-cli` for other resources.
Keep local launches and Run, Task and worker queries on `--environment local`. Scope operations
to the recorded Run with `--run` where supported. Preserve other Run bindings.
Load the orchestration guide's `references/low-level-topology.md` for custom terminals.
Launch with the routed model and effort. Register the existing terminal for its Task with
`worker-start --task <task_id> --terminal <handle>`. The terminal determines the worktree,
model and effort.
Follow each receipt's next action. Resolve uncertain startup or cleanup through Orca Orchestration
before another mutation. When a required operation is unsupported, use the current phase's failure
path. Preserve the sandbox requirements in `references/routing.md` during every recovery.

## 3.0 Receive orchestration messages

1. Follow Orca Orchestration for waiting, message consumption, and recovery of interrupted reads.
2. Save the current phase and worker identities before yielding. Keep the run `active` while it
   awaits workers. Reserve `awaiting_input` for a decision the human must make.
3. Correlate messages with this run's recorded active Orca task and dispatch ids. Record messages
   for superseded attempts without applying them to the current attempt. Ignore other runs' mail.
4. Resolve questions within the approved brief. Defer decisions outside the delegated authority.
5. Follow Orca Orchestration to inspect and continue stopped workers. Silence or a timeout alone
   does not authorise stopping or replacing a worker.
6. Confirm success and check that the report belongs to the current assignment and revision.
   Resolve missing, stale or incomplete evidence before relying on it. A valid report describing
   incomplete coverage is still useful. Carry its gaps forward.

Orca Orchestration owns task and dispatch settlement. Follow its recovery instructions for failed
attempts. Do not manually mark a worker's reported failure as successful.

Orca task state records the worker signal. The manifest records whether the coordinator verified and
merged the result.

## 4.0 Dispatch a phase worker

Phase workers are scouts, fact checks, planners, critics, the acceptance check, browser
verification, reviewers, and QA.
Builders follow Phase 5 and the rules for every worker below.

1. For a worker in `<WT>`, record the shared HEAD as `start_head`. Resolve the role
   context, skill names, unique report path and browser instructions where relevant.
2. Create the Orca Task under the recorded Run with that spec. Use a stable pointer
   to the generated packet for builders. For QA use the reserved output path below.
3. Record the returned Task in its phase group, `tasks` or `qa`. Preserve the original
   `task_id` and use `active_task_id` for the current Orca assignment.
4. Use [the worker helper](#worker-helper), then [confirm delivery](#confirm-delivery).
   Only register a terminal manually when reconciling an incomplete handoff or when
   the installed CLI requires it. Follow the same routing and ownership rules.

### Worker helper

Use `scripts/dispatch.py` with the resolved local Orca executable. Record
`requested_model` and `requested_effort` from routing first. Record the run-owned
worktree in `resources.worktrees`. Phase reports use absolute paths in `scratch/`.

```bash
python3 "$SCRIPTS/dispatch.py" prepare "$RUNDIR" --task "$ID" --content "$CONTENT"
python3 "$SCRIPTS/dispatch.py" start "$RUNDIR" --task "$ID"
python3 "$SCRIPTS/dispatch.py" inspect "$RUNDIR" --task "$ID"
python3 "$SCRIPTS/dispatch.py" collect "$RUNDIR" --task "$ID" --settled
```

`$ID` is the original recorded task ID. Use `prepare` only for builders and QA, after
confirming setup. For QA use the reserved output procedure in Phase 8. For builders
supply [assignment content](context/builder.md). Check the packet before `start`.

`start` records the launch and terminal before making one supervised assignment. Inspect
the receipt, including any `next` action. A pending handoff still needs confirmation.
After delivery set `handoff=confirmed` via `run_state.py task`. `inspect` reads once
and consumes no messages. Use Orca Orchestration for questions, delivery corrections,
recovery and cleanup. Never run watchers or automatically replay unknown operations.

After confirmed successful settlement inspect the report for this assignment and revision.
Only then use `collect --settled`. Serialize helper mutations for a run. Workers still
execute concurrently. For QA collect screenshots separately. When a failure
is confirmed, record attempts and mark `handoff=settled`. Preserve old evidence and move
any earlier report before collecting another. For authorised retries restore a failed
builder to `ready` and keep its worktree. Use `start --retry-of <dispatch_id>` after
preparing a fresh dedicated output if needed. Follow-ups with a new
Orca Task retain their pipeline ID. Do not charge a correction for operational recovery.

For every worker, including builders:

- Follow Orca Orchestration for readiness, delivery confirmation, and command failure. Do not
  resend a task or start a replacement while the previous operation's outcome is unresolved.
- Before reusing a report path, confirm the previous writer stopped and move any old report
  to a unique path under `scratch/history/`. Update references to the archived report.
- Record requested and observed model and effort separately. Use reliable runtime or worker
  evidence, leaving unknowns null. Preserve attribution when an attempt changes.

### Confirm delivery

Check every assignment, retry and follow-up, including builders. Before yielding, account
for every intended worker in the wave. Match each assignment to its Task, Dispatch and
instructions. A terminal launch alone proves nothing about delivery. If a receipt is
pending, follow its next action and check again on the next wake.

Look for the worker acting on its assignment, such as reading the task packet, investigating
the relevant code or asking a task-specific question. Use the receipt's next action and
Orca's `worker-show` and bounded `worker-read` when needed. Follow Orca's wake protocol
for pending work. Avoid polling, mandatory acknowledgements and raw terminal input.

If the worker appears idle, check your own handoff first.

- If you launched a terminal but never assigned the Task, use the existing terminal
  with `dispatch.py start "$RUNDIR" --task "$ID" --existing` after confirming
  `handoff=unassigned`. Avoid duplicate registration.
- If a confirmed live Dispatch lacks instructions or is waiting at an empty prompt,
  correct the packet if necessary. Use `orca orchestration send --to dispatch:<dispatch_id>`
  to supply the task or prompt the worker to read its assignment. Check the receipt and
  confirm the worker begins the intended work.
- If `worker-start` or `send` returned an error, follow the CLI's recovery instructions
  for that request. Do not treat an error as proof you omitted the assignment.
- Outcome uncertain? Reconcile the request with Orca (`request-show` when available) and
  check current work before sending anything again. A busy worker, pending permission,
  quiet output or an unverified process is insufficient cause to restart.
- If the worker still cannot begin, diagnose the blocker. Once safe to replace it,
  restart with the assignment through [worker recovery](#60-recover-a-worker) and check
  delivery again. Correcting an omitted handoff costs no retry or code fix cycle.

Use Orca Orchestration to inspect worker status and output. Structured completion outcomes and
designated report files are the result; status output alone is not.

## 5.0 Collect a phase worker

1. Collect through [Receive orchestration messages](#30-receive-orchestration-messages) until the
   dispatch settles. Resolve questions and permission prompts before considering a retry.
2. Apply the report check above. Confirm the worker addressed the assigned scope.
3. For a worker in `<WT>`, run the read-only check. For a parallel panel, defer the check until
   every worker and allowed retry has reached a terminal outcome, then check the whole panel once.
4. Record trustworthy reports in the manifest and carry any gaps forward.
5. Follow [Manage terminals and worktrees](#70-manage-terminals-and-worktrees) for cleanup or reuse.

### Read-only check

After a read-only worker or panel finishes, check implementation changes and compare HEAD
with the recorded `<H>`. Keep the baseline stable while the panel runs.

```bash
git -C <WT-PATH> status --porcelain -- ':!.agents/orca/orchestration'
git -C <WT-PATH> rev-parse HEAD
```

Investigate unexpected changes in context. Resolve changes attributable to this run when safe,
preserve unrelated or uncertain work and judge whether the reports remain trustworthy.
Record material incidents and repeat affected checks as needed.

## 6.0 Recover a worker

For a confirmed failure or unusable result, inspect the assignment, delivery and cause.
Fix what you can within the approved brief. Continue the existing worker when appropriate.
For settled success with missing evidence, request a follow-up under the sandbox policy below.

Allow up to **three retries after the initial attempt** per assignment, including replacements.
Retry only when the cause has changed or a transient problem has cleared. Keep the assigned
model and effort, subject only to the exception in `routing.md`. Record retries and preserve
the count across restarts. Reconfirm delivery each time.

Before replacing a worker, confirm the previous writer stopped. Preserve its work, branch,
reports and dispatch history. Retry a failed execution on the same Task in its owning Run with
`--retry-of`,
following Orca's recovery instructions, sandbox policy and circuit breaker. Never bypass a
breaker or start a second writer to resolve an unknown outcome. Orca can stop a chain
after three failed starts, before the workflow's retry allowance is exhausted. Follow
[the circuit breaker procedure](recovery.md#handle-the-orca-circuit-breaker) then.

If recovery cannot progress, record the gap and continue independent work. Apply the phase's
coverage policy when the remaining evidence suffices. If essential work cannot continue,
[interrupt the run](recovery.md#interrupt-a-run) for resumption. A completed report that
identifies defects or incomplete coverage is evidence, not a worker failure.

## 7.0 Manage terminals and worktrees

- Inspect setup before creation. Reuse that assessment unless configuration or scripts change.
  Inherit repository setup policy unless an authorised override is needed. Confirm required
  setup completed before dispatch. Respect configured tabs and terminals. Retain the integration
  worktree's startup terminal until teardown and leave pre-existing resources alone.
- Record the actual worktree id, path and branch. If creation is uncertain, reconcile the
  request using Orca's receipt or replay instructions before trying another create.
  For worktree setup failures, diagnose and retry setup once when appropriate. Preserve useful work.
  Follow the phase's failure path if recovery fails.
- Let Orca release managed workers. Reuse conversations only through operations that preserve
  the sandbox. A normal dispatch message can reopen a closed worker. For a follow-up requiring
  a new process, register a freshly sandboxed terminal for a follow-up Task with the existing
  assignment and relevant reports. Keep it linked to the original pipeline task.
- Reconcile run-owned browser pages and profiles before retry or teardown. Clean up only
  confirmed run-owned resources after their worker finishes. Release temporary profiles once
  all their pages close. Record any unresolved identities.
- Before removing a task or QA worktree, confirm no worker can still write to it. Resolve every
  recorded dispatch's resources through Orca Orchestration. Use `orca-cli` for separately created,
  run-owned terminals only after confirming their identity and that no worker still uses them.
  Respect retention and ownership refusals. Record unresolved resources as partial cleanup.
- Remove task worktrees after verified success, including `no_change`. For failed work,
  preserve the branch. Retain dirty worktrees or any worktree whose removal could lose work.
  Use the explicit worktree id and check Orca's removal receipt for the branch outcome.
  Record retained work in the manifest and summary and mark cleanup partial.
- Apply the concurrency cap only to builders. Scout, fact-check, planner, critic, acceptance-check,
  browser-verification, reviewer, and QA terminals are additional phase-bound resources.

## Browser testing

Use `orca-cli` and load its bundled `references/browser.md`. Open a visible Orca browser pane
beside your terminal in the assigned worktree with `tab create --split right`. Use disposable
test data. Select a run-owned isolated profile with `--profile` when opening the page,
unless an existing test session is authorised.
Leave the user's tabs, profiles and active worktree alone.

Send the coordinator the worktree, page and run-owned profile ids when created. Target each
page explicitly with `--page <browserPageId>`. Use Orca screenshots and copy the returned
files into the assigned evidence directory with unique names. Redact sensitive details.

Close only the pages you created and stop servers you started. Report any resources still
open. If browser testing is unavailable, continue useful code-level checks and identify
the behaviour that remains unverified for the coordinator's readiness decision.

## 8.0 Operational safety

- Code reaches the target branch only through a human-approved PR. The human owns approval and
  merge.
- Only `<RUN-BRANCH>` may reach the remote, and only in Phase 9.
- Workers write code only in their assigned worktree.
- Workers write under `<RUNDIR>` only to their designated files.
- Enforce read-only workers through the read-only check above.
- Builders and QA write reports and QA screenshots only in their assigned `<OUTPUT_DIR>`.
  The coordinator collects these into the run record. QA experiments stay in its disposable
  worktree.
- Never merge the QA branch.

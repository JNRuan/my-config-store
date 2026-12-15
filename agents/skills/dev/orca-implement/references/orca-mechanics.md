# Orca runtime mechanics

This file defines the integration policy for `/orca-implement`. Use Orca Orchestration to register
and manage supervised workers. Load the `orchestration` skill and follow its instructions for
assignment, messages, follow-ups, recovery, and cleanup. Use `orca-cli` for other Orca resources.

Phase instructions own workflow, verification, retry limits, and resource ownership.
`references/routing.md` owns sandboxed launch commands. Orca Orchestration owns command syntax,
response fields, and worker lifecycle mechanics.

## 1.0 Record run ownership

1. Keep creation receipts until the manifest exists, then record resource identities as Orca returns them.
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
4. Resolve questions within the approved brief. Use the Human touchpoints rule for other decisions.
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

1. For a worker in `<WT>`, record `<WT>` HEAD as `<H>`.
2. Resolve every required value in the role context and task template. Include the
   [browser testing](#browser-testing) instructions in browser verification and QA assignments.
3. Launch the routed sandboxed terminal from `references/routing.md`, titled `<role>:<slug>`.
   Record it as a run-owned terminal before assignment.
4. Register that terminal and assign the task under this run through Orca Orchestration.
5. Record the task, dispatch, and worker identities returned in the manifest. Record terminal
   metadata only when Orca identifies a terminal. Confirm assignment through the startup receipt.

For every worker, including builders:

- Follow Orca Orchestration for readiness, delivery confirmation, and command failure. Do not
  resend a task or start a replacement while the previous operation's outcome is unresolved.
- Before reusing a report path, confirm the previous writer stopped and move any old report
  to a unique path under `scratch/history/`. Update references to the archived report.
- After one confirmed recovery failure, follow the current phase's failure path. Builders enter fix
  or retry handling.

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

## 6.0 Retry a phase worker

For a confirmed failed attempt or a settled dispatch with a missing or unusable report:

1. Follow Orca Orchestration's recovery instructions. Confirm the previous worker stopped before
   starting a replacement or closing its terminal. Leave unresolved resources intact.
2. For execution failure, retry the same Task in its owning Run through a fresh sandboxed
   terminal. Use the routed fallback when the model is unavailable. Keep panel roles distinct.
3. For a settled success with unusable evidence, assign follow-up work under the sandbox policy
   below. Record the returned identities and retain the previous dispatch id before collection.

Retry each worker once, subject to Orca Orchestration's recovery requirements and circuit breaker.
The phase says what happens when the retry also fails.

## 7.0 Manage terminals and worktrees

- Inspect setup before creation. Reuse that assessment unless configuration or scripts change.
  Inherit repository setup policy unless an authorised override is needed. Confirm required
  setup completed before dispatch. Respect configured tabs and terminals. Retain the integration
  worktree's startup terminal until teardown and leave pre-existing resources alone.
- Record the actual worktree id, path and branch. If creation is uncertain, reconcile the
  request using Orca's receipt or replay instructions before trying another create.
  Diagnose confirmed setup failures and retry once when appropriate, preserving useful work.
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
  The coordinator collects these into the run record. QA experiments stay in its disposable worktree.
- Never merge the QA branch.

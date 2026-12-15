## Phase 5: Build

Read `references/context/builder.md`. Confirm both approvals are current before dispatching build
work. For deviations follow [adapt the approach](../recovery.md#adapt-the-approach).

Register the build tasks and their dependencies. Orca task specs are immutable, and a task's
worktree path and dependency outputs are unknown until it becomes ready. Each task spec therefore
holds only the agent-task pointer from the builder context.

For each planned task, use title `{seq}-{slug}`, set dependencies by owned build-task id, resolve
the builder context's required task-spec values, and use its Orca task spec.

Record every returned task id in `run-state.json` as the build-owned set. This set contains build
and fix tasks only. Keep scout, fact-check, planner, critic, acceptance-check, browser-verification,
and reviewer task ids in their phase dispatch records, and the QA task id in the QA record.

### Dispatch ready tasks

Mark pending tasks ready only after all dependencies are `merged` or `no_change` in the manifest.
Orca can mark a task ready before integration passes. Run no more builders than the
concurrency cap in
`references/routing.md`.

For each ready task:

1. Create the task worktree from `<RUN-BRANCH>` with parent `<WT>`. Record its actual
   id, path, branch and starting commit. Confirm
   [setup](../orca-mechanics.md#70-manage-terminals-and-worktrees).
2. Supply the assignment content described in `references/context/builder.md`. Use the
   [worker helper](../orca-mechanics.md#worker-helper) to prepare the packet and start
   the worker. Verify both approvals and check each assignment before releasing the wave.
3. [Confirm delivery](../orca-mechanics.md#confirm-delivery) for every worker and follow-up.

### Collect workers

Collect `worker_done`, `escalation`, and `question` messages using [Receive orchestration
messages](../orca-mechanics.md#30-receive-orchestration-messages). Follow Orca Orchestration
for waiting and keep the run `active` while it awaits workers.

Handle each message that matches an active dispatch by type:

- Answer questions and escalations within delegated authority. Update affected task
  instructions. For shared conflicts see [Stop contract drift](#stop-contract-drift).
  Apply [decisions outside authority](../recovery.md#decisions-outside-authority) when needed.
- `worker_done`: for a successful outcome, run the task verification and merge procedure below.
  Handle a failed outcome through Orca Orchestration's recovery instructions and the run's retry
  limits. After a verified success, dispatch newly ready tasks from the build-owned set up to the
  concurrency cap.

Continue until every build-owned task is `merged`, `no_change` or `failed`, with no unsettled
attempts. Follow-up Orca Tasks remain associated with their original pipeline task.

### Recover a stopped worker

Use [worker recovery](../orca-mechanics.md#60-recover-a-worker). Preserve the task
worktree, branch, committed progress, dependency edges and assignment history. Resolve
questions and permission prompts within the authority rules. Record returned
identities before continuing. Operational recovery preserves problem allowances.

### Verify a completed task

Orca Orchestration settles the task and dispatch from the worker's outcome. A successful outcome
does not prove the work is correct or ready to merge. Keep the manifest task unmerged until every
check below passes.

1. Compare the task branch with its recorded starting commit:

   ```bash
   git log <starting-commit>..<task-branch> --oneline
   ```

2. Require a clean task worktree:

   ```bash
   git -C <task-worktree> status --porcelain
   ```

3. Accept a branch with no new commits only when the worker reported an explicit no-change outcome
   and the worktree is clean.
4. Check `<OUTPUT_DIR>/report.md` against the assignment and task HEAD. Use the
   worker helper to collect it into `tasks/`. Resolve missing, stale or incomplete
   evidence before accepting the result.
5. Inspect the diff and verification evidence. Investigate gaps and repeat checks where warranted.
6. Confirm the implementation satisfies the task's intent, requirements and shared contracts.
   Record the implementation commits and their actual contributors for PR attribution.

Resolve unexplained worktree changes and evidence gaps before merging. For a failed
check or unmet requirement use [problem recovery](../recovery.md#resolve-a-problem).
Update the packet with the correction, evidence and prior attempts. Track the returned
Orca identities and verify the follow-up before proceeding.

### Merge a verified task

For an explicit no-change result with no new commits, verify the intended outcome against the
integrated
HEAD, including the relevant checks. If the outcome is unmet, request the outstanding work.
Otherwise finalise as `no_change` without a commit or merge. A fix without changes only
resolves a finding when the original problem is demonstrably gone.

Merge each verified task that produced changes immediately.

1. Merge the task branch into `<RUN-BRANCH>` in `<WT>`:

   ```bash
   git -C <WT-PATH> merge --no-ff -m "orca: merge task <task-title>" <task-branch>
   ```

   `--no-ff` gives each merged task one merge commit on `<RUN-BRANCH>`, even when a fast-forward is
   possible. The first-parent history then reads one line per task, and `merge_commit` always names
   a real merge.
2. Resolve a trivial text conflict yourself only under the coordinator's exceptions in the run-wide
   rules.
3. For a semantic conflict:

   1. Abort the merge.
   2. Register a conflict-resolution fix task.
   3. Require that task to merge the original task branch into its fix branch and produce the
      conflict-resolution commit.
   4. Keep the original task marked `completed` in the manifest until the conflict task merges.
   5. Collect and verify the conflict task through the normal build flow.
   6. Merge the conflict task, then continue finalising the original task.

4. Immediately record the actual merge SHA and set `status=integrated` before running
   affected integration checks. For a conflict fix record the commit that actually brought
   the original changes into the integration branch. Dependants remain blocked.

If an integration check fails, keep the merge identity and start the fix from the current
integration HEAD without making it depend on the failing task. Charge the same problem
across nested fixes and conflict-resolution tasks. Recheck affected boundaries after fixes.

If recovery ends unsuccessfully, mark the task failed and retain its integration SHA.
Assess whether a targeted correction or authorised revert can safely isolate run-owned
changes. Preserve inherited and unrelated work. Reverify affected behaviour and record
what remains on the branch. Deliver a draft when useful and safe.

### Finalise a verified task

1. After integration passes, mark the integrated task `merged`. For a verified
   `no_change` outcome leave `merge_commit` null and record the evidence and HEAD in `summary.md`.
2. Allow dependent tasks to become ready.
3. Clean up every recorded attempt's worker resources through Orca Orchestration.
4. Follow [Manage terminals and worktrees](../orca-mechanics.md#70-manage-terminals-and-worktrees)
   for separately recorded terminals. Confirm no worker can still write to the worktree.
5. Remove the task worktree by its recorded id through `orca-cli`. Confirm removal or
   retain unresolved resources and record partial cleanup.
6. Check the removal receipt. If the run-owned branch remains after removal, use
   `git -C <WT-PATH> branch -d <task-branch>`. Preserve a branch Git refuses to delete.
7. Update the manifest.
8. Dispatch newly ready tasks from the build-owned set up to the concurrency cap.

### Stop contract drift

When implementations diverge on a shared interface, resolve the contract once using
the approved intent and current evidence. Follow [adapt the
approach](../recovery.md#adapt-the-approach).
Relay the decision to every affected worker and verify the boundary.

### Create fix tasks

Use a direct coordinator correction only under the ownership rules. Otherwise use the
normal build flow and the existing problem ID for:

- whole-run verification failures;
- code-review findings;
- adversarial-QA findings;
- semantic merge conflicts;
- contract-drift conformance.

For each fix task:

1. Classify its complexity with the task-complexity rubric.
2. Select the model and effort from the matching builder row in `references/routing.md`.
3. Continue the run's task sequence numbering.
4. Create the task worktree from the current `<RUN-BRANCH>`.
5. Write its agent task.
6. Dispatch, collect, verify, merge, and clean up through the normal build flow.

Use one fix task for a wave by default. Split a wave only when the fixes are independent and the
saved execution time exceeds the coordination cost. Add dependencies between split tasks when their
changes are not independent.

### Simplify the integrated build

After the planned build tasks settle, skip simplification if this run introduced no
implementation changes since `<START_SHA>`. Otherwise run one `{seq}-simplify` fix task in its
own worktree
on the integrated implementation. Use the Simplify routing row and `origin_phase=simplify`.
Give the worker the approved brief, plan and relevant contracts. Include the mapped
`{simplify-skill}` instructions in its packet or supply a readable copy of that skill's
`SKILL.md`. Explicitly request **apply** mode for `<START_SHA>..HEAD`, excluding run artefacts.

The worker may improve internal implementation choices, including interfaces introduced by
this run, when it can establish that behaviour, security guarantees, deliberate design
decisions and contracts relied on outside the change are preserved. Do not change inherited
work merely to simplify it.

Leave uncertain improvements and those requiring a design or contract decision unapplied.
Report worthwhile proposals with their location, benefit and reason for deferral. Skip nits
and speculative ideas. These proposals go to the coordinator for one optional PR comment.
They neither pause the run nor affect readiness. Handle actual defects through normal
verification and review.

Have the worker commit worthwhile changes in the recorded style. Verify the result through
the normal build flow, including its no-change path.

If the worker remains unavailable or simplification cannot verify, preserve the verified
implementation,
follow normal failed-task retention rules, record the limitation and proceed to Phase 6
without a replacement. Check applied changes like any other task.

## Failure handling

### Resolve a problem

Track one stable problem ID across tasks and phases. Reuse a finding ID when available.
Use the same ID for a persisting cause even if the symptom or worker changes. Distinct
defects have independent allowances.

Allow up to three meaningful corrective attempts per problem. Count a proposed correction
once, including coordinated changes across tasks. Record the approach before dispatch
and the outcome and evidence after verification. Resume an unfinished attempt in place.
An operational retry to complete the same correction consumes no additional fix attempt.

Inspect the failure before trying again. Continue with the same worker, change the
approach or use a replacement when it adds value. Preserve prior work and confirm the old
writer stopped. Brief a replacement on evidence, previous attempts and what to do differently.
Avoid spending the allowance when no credible approach remains.

If unresolved, record the impact and remaining work. Apply the failure procedure to
affected tasks. Continue independent work towards safe delivery. Reconsider only on new
evidence within the remaining allowance. Never recreate an exhausted fix in another phase.

### Handle permanent task failure

1. Mark the pipeline task `failed` in the manifest. Settle any outstanding Orca assignments through
   Orca Orchestration; do not rewrite a successful worker outcome as an execution failure.
2. Mark its build-owned dependants `failed` with reason `dependency failed`.
3. Resolve all recorded worker attempts through Orca Orchestration.
4. Remove its worktree only after [Manage terminals and
   worktrees](orca-mechanics.md#70-manage-terminals-and-worktrees) permits it, preserving its
   branch and any uncommitted work.
5. Record every attempt and the preserved branch in `summary.md`.

Continue every task that does not depend on the failed task through dispatch, collection,
verification and finalisation. Record each acceptance criterion that only failed tasks cover as
`not met` with reason `task failed`, create no fix task for it, list it under Remaining in
`summary.md` and consider its impact in Phase 9.

### Decisions outside authority

Before approval, collect the decision in the brief or plan. After approval protect the
existing boundary. Choose a safe in-scope alternative or leave that portion undone.
Record the question, evidence, recommendation and effect on delivery in `summary.md`.
Settle affected workers, finish independent work and surface material outstanding decisions
in a draft PR. Interrupt only when safe publication of useful work is impossible.
An explicit cancellation runs the abort routine with status `blocked`.

### Run the abort routine

The abort routine is safe to run more than once. It ends the run without a PR. Use it only for:

- an unrecoverable setup failure after manifest creation.
- rejection at a human review or explicit cancellation at any time.
- a run with nothing to deliver and an unmet or unverified outcome.

Use run status:

- `failed` for a setup failure or an unsuccessful run with nothing to deliver.
- `blocked` for a rejection or cancellation.

Then:

1. Mark this run's remaining non-terminal tasks `failed`.
2. Resolve run-owned worker attempts through Orca Orchestration. Record any unsettled or unresolved
   resources; marking a pipeline task failed does not prove its worker stopped.
3. Clean up run-owned browser resources, terminals and worktrees through [Manage terminals and
   worktrees](orca-mechanics.md#70-manage-terminals-and-worktrees), preserving task branches
   and uncommitted work. Retain a worktree while its worker state is unresolved.
4. Delete a disposable QA branch only after its worktree is removed.
5. Keep the integration worktree and run branch for inspection.
6. Complete `summary.md` in the shape of `references/templates/summary-template.md`. Set `finished`
   and fill every section.
7. Update `run-state.json`.
8. Retain the run record locally. Report the failure or blocker and any unresolved workers
   to the human. Do not commit or publish the run record.

### Adapt the approach

Investigate shared causes when failures recur. Distinguish a flawed assumption from
environmental trouble, a missed handoff or an incompatible dependency. Preserve the
approved outcome and decisions. Stop only affected work while resolving a shared contract.

For significant changes, record the reason, revised approach, affected contracts and
verification consequences in `summary.md`. Fact-check changed assumptions and obtain
independent critique when useful. Give the reviewer the proposed deviation and approved
baseline. Keep this technical advice separate from human approval.

Reconcile active writers, update affected packets and relay changes before releasing
dependent work. Retain prior task history and problem IDs. If immutable Orca specs must
change, supersede only the affected unmerged work, respecting any recovery restrictions.
Do not spend repeated attempts on the same failed approach without new evidence.

### Interrupt a run

Try to recover within existing authority first. Finish independent work where possible.
If safe delivery of useful work is still possible, record the limitation and continue.
When the coordinator cannot recover or safely deliver useful work, preserve
the phase, worker identities, retry counts, worktrees and outstanding work. Set
`status=interrupted`, record the cause, attempts and next safe action in `summary.md`,
render the local page and tell the human. Preserve a frozen publication snapshot unchanged
and use the local timeline instead. Resume only once the blocker is resolved. Use
`awaiting_input` only during brief and plan review.

### Resume a run

Read the [setup instructions](phases/setup.md) for the recorded worktree and
[delivery instructions](phases/delivery.md) when publication has begun.

`resume <RUN>` names the run. `resume <RUNDIR>` names its run folder. Resolve a run name to the
worktree of that name in Orca's worktree list. When none exists, the run adopted a worktree. Find
the Orca worktree whose path holds `.agents/orca/orchestration/<RUN>/run-state.json`. Derive
`<RUNDIR>` as Phase 0 step 8 does. Stop when the worktree or `run-state.json` does not exist, or
when the recorded status is terminal.

Load the run mechanics as Phase 0 step 1 requires. For `ready_for_pr`, reconcile the delivery
snapshot, Git HEAD, remote branch and any matching PR before continuing Phase 9. Finish an
interrupted artefact commit only if missing, checking the staged paths against the allowed set.
Reuse an existing verified commit and PR. Resolve only unfinished publication steps, including
the optional comment. Leave the snapshot unchanged and record recovery in the local timeline.
Return after handling publication.

Start with `python3 "$SCRIPTS/run_state.py" resume "$RUNDIR"`. Treat its summary as
recorded state. Reconcile against live Orca before acting. For earlier phases read
`summary.md` and the applicable approved
documents and assets. Load the current phase instructions, outstanding task packets and
evidence needed for the next decision. Consult history when resolving gaps, conflicts or
previous findings. Recover missing required records before relying on them.

Then reconcile the manifest with live state:

1. If resuming setup, finish Phase 0 using the recorded worktree. Use Git to establish which
   branches have merged. Recover the integration SHA before rechecking any incomplete
   integration. Mark a task `merged` only after integration verification passes.
   Preserve verified `no_change` outcomes without a merge.
2. Treat live Orca dispatch state as authoritative over manifest dispatch status.
3. Reconcile active and superseded dispatches through Orca Orchestration. Recover worker identities
   from live state and initialise missing manifest fields as `references/run-state.md` describes.
   Do not infer ownership from terminal titles.
4. Recover pending and previously consumed completion messages through Orca Orchestration before
   assigning more work. Record any follow-up task and dispatch identities.
5. Identify unfinished work and unmerged branches from existing task-branch commits.
   Reconcile delivery and approvals before dispatching or merging anything.
6. Resume plan critique from recorded input/output digests and consecutive round numbers. Complete
   any pending material revision's critique before approval. Preserve all recorded round and
   problem attempts, including fixes that crossed phase boundaries.
7. Check document and asset digests against both approval receipts before assigning more build or
   fix work. Restore exact approved bytes from trusted history when available. If approval
   cannot be established, do not proceed on assumed consent. Follow the legacy
   migration rules in `references/run-state.md`; never infer approval from an old opt-out flag.

Check delivery for every outstanding assignment before retrying. Preserve operational retry
counts and review budgets. Restore an interrupted run to `active` once safe to continue.
Record the resumption and every reconciliation in `summary.md` and continue from the recorded phase.

For `awaiting_input` resume the pending approval review. For legacy operational questions
apply [decisions outside authority](#decisions-outside-authority).

### Handle the Orca circuit breaker

Stop automatic retries for that Task. Record and report the failure as the installed
guide requires. Never bypass the breaker by creating another Task or Run. Only explicit
user-directed recovery may reopen that Task. Continue independent work when permitted
and disclose missing coverage in delivery. If recovery is essential and safe delivery
is impossible, interrupt with the exact action required.

Never run `orca orchestration reset`. The orchestration store is shared with other runs.

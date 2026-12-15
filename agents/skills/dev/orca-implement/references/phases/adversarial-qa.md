## Phase 8: Final adversarial QA

Adversarial QA attempts to break the committed implementation after code review and post-review
verification. Run QA once. Record functional and security coverage separately. Use a browser
only for affected browser behaviour.

Require a clean integration worktree:

```bash
git -C <WT-PATH> status --porcelain
```

### Apply the QA policy

When `qa_policy` is `skip`:

1. Do not create a QA task, terminal, worktree, dispatch, or findings file.
2. Set `qa.status` to `skipped` and `qa.reason` to `run complexity policy` in `run-state.json`.
3. Continue to Phase 9.

When `qa_policy` is `run`, run the procedure below. If no builder merged changes,
route QA across models from the highest-complexity assigned builder or, if none, the coordinator.

### Prepare the QA worktree

1. Record:

   ```bash
   QA_HEAD=$(git -C <WT-PATH> rev-parse HEAD)
   ```

2. Create a disposable worktree named `<RUN>-qa` from the current `<RUN-BRANCH>` with parent `<WT>`.
3. Record its id, absolute path, and actual branch.
4. Confirm setup through [Manage terminals and
   worktrees](../orca-mechanics.md#70-manage-terminals-and-worktrees).
5. Confirm that the QA worktree HEAD equals `QA_HEAD`.

The QA worktree is disposable. Never merge its branch.

### Run and collect QA

Run `python3 "$SCRIPTS/dispatch.py" prepare "$RUNDIR" --qa` to reserve the output
directory. Resolve `references/context/adversarial-qa.md` with the returned path in
`scratch/qa-task.md`. Use a stable pointer to this file as the immutable Orca Task spec.
Record `qa.task_id` and `qa.active_task_id`, head, worktree and routing. Use the
[worker helper](../orca-mechanics.md#worker-helper) to dispatch, confirm delivery and
collect. Update the packet for fresh outputs on recovery after the prior worker stops.

On successful completion:

1. Collect `<OUTPUT_DIR>/qa-findings.md` as `<RUNDIR>/scratch/qa-findings.md` and its screenshots
   under `<RUNDIR>/screenshots/`. Confirm the report covers this assignment at `QA_HEAD`.
   Resolve stale
   or missing reports through the retry procedure. A valid `INCOMPLETE` verdict is evidence
   of a coverage gap. Carry material gaps into `summary.md` and the readiness decision.
2. Record the report verdict in `qa.verdict` and set `qa.dispatch_status` to `completed`.
   Keep `qa.status` as `pending` until triage, accepted fixes and verification finish.

For a failed assignment or missing report use [worker
recovery](../orca-mechanics.md#60-recover-a-worker).
Before replacing a worker, confirm it stopped and preserve its evidence. Before a fresh attempt,
reconcile the disposable worktree against `QA_HEAD`. Preserve anything of uncertain
ownership and record any replacement worktree through Orca. If still unavailable, record
`dispatch_status=failed`,
`status=not_verified` and the reason in `qa`. Disclose the gap and continue to Phase 9 after
cleanup if remaining evidence suffices. Interrupt if essential work is blocked.

In all cases:

1. Clean up recorded QA attempts through Orca Orchestration. Resolve their separately recorded
   terminals through [Manage terminals and
   worktrees](../orca-mechanics.md#70-manage-terminals-and-worktrees).
2. Confirm no worker can still write, then remove the QA worktree by its recorded id and mark it
   `removed`. If cleanup is unresolved or refused, retain it and record partial cleanup.
3. Delete the QA branch only after the worktree is removed.
4. Confirm that you never merged the QA branch.

### Triage and fix QA findings

Write `review/qa-review.md` as a self-contained review using the
[Phase 7 triage rules](review.md#write-the-round-review). Include the QA verdict,
separate functional and security coverage and gaps. Preserve expected and observed
behaviour, exact reproductions and regression test suggestions. Record accepted counts
in `qa.accepted_findings`. Use existing finding IDs and remaining attempts.

Create accepted fixes as Phase 5 fix tasks from the current `<RUN-BRANCH>`. Never make lasting fixes
in the disposable QA worktree.

After each correction:

1. Verify each fix task.
2. Rerun each finding's exact reproduction.
3. Rerun affected Phase 6 checks and incremental acceptance. Recheck affected browser
   flows, including indirect effects.
4. Record the fix commit or verified no-change outcome and revision-bound evidence in the
   QA review and `verification.evidence`.
5. Apply [problem recovery](../recovery.md#resolve-a-problem) for remaining failures.
   Record unresolved findings under Remaining in `summary.md`.

Set `qa.status` to `completed` and clear `qa.reason`. Record the final QA, fix, and verification
evidence. If fixes changed the implementation, apply
[the review decision](review.md#decide-whether-to-review-again) within the existing cap.
Otherwise proceed to Phase 9.

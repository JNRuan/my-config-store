## Phase 0: Setup

Complete every step in order before Phase 1.

1. **Load the run mechanics.**

   Follow the entry point's [dispatch and recovery](../../SKILL.md#dispatch-and-recovery)
   instructions. Read [initial manifest](../run-state.md#initial-manifest) before setup.

2. **Read the working directory.**

   ```bash
   git branch --show-current                                # <CURRENT_BRANCH>
   git status --porcelain                                   # empty means clean
   git rev-parse --git-dir; git rev-parse --git-common-dir  # a linked worktree when they differ
   # succeeds when Orca manages this worktree; gives its id and path
   orca worktree current --json
   # <PRIMARY-PATH>, the primary checkout
   git worktree list --porcelain | awk '/^worktree /{print $2; exit}'
   ```

   Resolve `<DEFAULT_BRANCH>` from `origin/HEAD`. When that is unset, use
   `gh repo view --json defaultBranchRef -q .defaultBranchRef.name`.

3. **Settle the branch role.**

   Honour explicit starting and target branches from the invocation. Inspect the task
   and repository for context. Default to the repository's default branch when working
   there. If a non-default branch's role is ambiguous, resolve it during intake before
   creating dependent resources. Distinguish building on personal commits, targeting a
   shared branch and ignoring an unrelated checkout.

   Set `base_ref` to the PR target. Set `start_ref` to the selected starting branch,
   or null to start from the target. Keep local changes untouched. Never adopt a dirty
   checkout. Use an isolated worktree from the selected commit when uncommitted work
   is unrelated. If the task depends on those edits, resolve their inclusion at intake.

4. **Pin the comparison and starting commits.**

   Resolve `START_SHA` from `start_ref` when set, otherwise from `base_ref`. For a personal
   starting branch, set `BASE_SHA` to its merge base with `base_ref`. Otherwise use
   `START_SHA` as `BASE_SHA`. Record both immutable commits.

   - Review the whole PR from `BASE_SHA`, including inherited work.
   - Use `START_SHA` to identify changes made by this run. Preserve inherited work unless
     the approved task explicitly requires changing it.

   Keep the selected baseline even when the remote has moved. Do not rebase or merge the
   target into the run branch to bring it up to date. The human handles this separately.

5. **Name the run.**

   Set `<RUN>` to:

   ```text
   {yyyymmdd-hhmm}-{ref?}-{run-slug}
   ```

   Build it from:

   - the UTC datestamp from `date -u +%Y%m%d-%H%M`;
   - the normalised source ref, such as `gh-123` or `lin-abc-123`;
   - a run slug from the source title or prompt, using lowercase alphanumerics and hyphens.

   Omit the source-ref segment for an ad-hoc prompt.

6. **Bind the Orca Run.**

   Create the Orca Run with objective `<RUN>`. Retain the Run id and creation receipts
   until you can record them in the manifest. If setup fails before then, use those
   receipts to reconcile run-owned resources. Preserve useful work, report the failure
   and any unresolved identities, and stop without requiring a run folder.

   Associate every task with that run id. Tasks and messages outside that run are not yours.

7. **Choose the integration worktree.**

   Inspect the repository's setup configuration and relevant scripts at the selected
   starting revision. Apply the setup policy in [Manage terminals and
   worktrees](../orca-mechanics.md#70-manage-terminals-and-worktrees).

   Adopt the current worktree only when clean, linked, Orca-managed and explicitly
   selected for implementation on its own branch, distinct from the PR target.
   Record its id, path and actual branch with `origin=adopted`. Leave pre-existing
   resources alone.

   Otherwise create the worktree named `<RUN>` with `--base-branch <start_ref>` if set or
   `--base-branch <base_ref>` otherwise. Link the source issue when available.
   Record `integration_worktree.origin` as `created`.

   Capture these values from Orca's JSON response:

   - `<WT>`, the worktree id;
   - `<WT-PATH>`, the absolute worktree path.

   Capture the actual branch as `<RUN-BRANCH>`. Use only captured names from this point onwards.

   `<WT>` is the integration point. Task branches merge into `<RUN-BRANCH>` there, and whole-run
   verification and code review run there. Every build and fix task receives its own worktree when
   Phase 5 dispatches it.

8. **Choose the run folder inside the integration worktree.**

   Set `RUNDIR="<WT-PATH>/.agents/orca/orchestration/<RUN>"`. If it already belongs
   to another run, resolve the collision before writing. The init helper creates the
   directory structure in step 9.

   Run files use these locations:

   ```text
   run-state.json                             run manifest
   summary.md                                 run narrative, started in Phase 0, finalised at
                                              Phase 9
   timeline.md                                one event per line, appended at every transition
   run-page.html                              status page rendered from the manifest, never
                                              committed
   plan/brief.html                            human-approved task contract
   plan/plan.html                             human-approved spec of record
   plan/assets/                               supplied designs and selected durable visual evidence
   review.html                                final human review, written in Phase 9
   tasks/{seq}-{slug}-agent-task.md           coordinator to builder
   tasks/{seq}-{slug}-report.md               builder to coordinator
   review/review-r<ROUND>.md                  review of record for the round
   review/qa-review.md                        QA review of record, when qa_policy is run
   screenshots/{description}_{sequence}.png
   scratch/scout-<slug>.md                    one per scouting lens
   scratch/planner-brief.md                   standalone brief every planner reads
   scratch/draft-<planner>.html               one per planner on the tier's panel
   scratch/fact-check-<CHECK>.md              one per initial or revision fact-check
   scratch/plan-pre-critique-r<ROUND>.html    the exact input to each critic round
   scratch/critique-<critic>-r<ROUND>.md      one per critic per round
   scratch/acceptance-check-<PASS>.md         acceptance-criteria check, one per pass
   scratch/browser-verification-<PASS>.md     browser check, one per pass
   scratch/<claude|codex>-review-r<ROUND>.md  one per code reviewer per round
   scratch/security-<reviewer>-review-r<ROUND>.md
                                              one per security reviewer per round in which
                                              security ran
   scratch/qa-findings.md                     QA worker report, when qa_policy is run
   scratch/outputs/<assignment>/              isolated builder and QA output paths
   scratch/history/                           earlier approved revisions and superseded reports
   scratch/publication.json                   local receipt after PR verification
   ```

   Append `.agents/orca/orchestration/` to the file named by
   `git -C <WT-PATH> rev-parse --git-path info/exclude`. That file is shared by every worktree of
   the repository and is never committed. Do not add a `.gitignore` rule. Write every artifact to
   disk as soon as you produce it. `scratch/` holds worker reports and the coordinator's working
   files and never reaches the branch.

9. **Initialise `run-state.json`.**

   Supply the [initial values](../run-state.md#initial-manifest) from intake and creation
   receipts to `python3 "$SCRIPTS/run_state.py" init "$RUNDIR" --input <file>` before
   the next Orca mutation. Keep the input outside the new directory.

   Record run-owned startup resources from the creation receipt. Exclude pre-existing
   resources in an adopted worktree. Confirm setup through [Manage terminals and
   worktrees](../orca-mechanics.md#70-manage-terminals-and-worktrees).
   Keep the integration worktree and manifest if setup fails. Use the abort routine
   if recovery fails.

   ```bash
   git -C <WT-PATH> branch --show-current
   # Confirm the recorded <RUN-BRANCH>.

   git -C <WT-PATH> rev-parse HEAD
   # Must equal START_SHA. Investigate a mismatch before proceeding. Never reset user work.
   ```

   Check whether repository setup provides what the task needs. If a required `.env`
   is missing, determine the impact without reading, printing or copying credentials.
   Use authorised provisioning or isolated fixtures. Raise essential missing resources
   with the brief or plan. Carry other limitations into verification.

10. **Start the summary and report the choice.**

   Start `summary.md` in the shape of `references/templates/summary-template.md`. The init helper
   starts `timeline.md` and renders the local run page.

   Include the worktree choice, source and target, pinned revisions, setup limitations
   and local run page path with the brief. Proceed to Phase 1.

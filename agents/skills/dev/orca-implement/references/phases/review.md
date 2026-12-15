## Phase 7: Code review

### Run a review round

Read `references/context/review.md`. Use one cumulative `code_review_cap` for the run,
including any review after QA. Resume an unfinished round in place.

1. Pin the current committed integration HEAD in `start_head`. Record the next round,
   `scope`, `prior_head` and `focus`. Round 1 reviews the full branch from `BASE_SHA`.
   For later rounds follow [Decide whether to review again](#decide-whether-to-review-again).
2. Dispatch both independent code reviewers together in `<WT>`. At Medium complexity
   or higher, include both security reviewers in the same wave in round 1 and on later full reviews,
   security findings or changes affecting security assumptions, sensitive operations or
   untrusted inputs. If uncertain, include them. Otherwise record `security_lenses_run=false`
   and `security_skip_reason`. Use the same HEAD for all reviewers and unique report paths.
3. In round 1, when browser policy is `run`, dispatch `browser-verification-<PASS>`
   alongside reviewers using `references/context/browser-verification.md`.
   Inspect the screenshots yourself. Record missing evidence as `not verified`.
   Update `browser_result`, `browser_verification.result` and the relevant acceptance
   verdicts in `summary.md`.
4. Use shared dispatch, collection and recovery for each assignment. Reuse a conversation
   only when the sandbox permits. Record missing reports in `missing_lenses`. Triage
   available evidence even when neither code reviewer completed. Record `no code review`
   in that case and disclose the gap.

### Write the round review

Write `<RUNDIR>/review/review-r<ROUND>.md`. It is the review of record for the round and stands
alone. A reader must not need the lens reports. Treat every completed code-review and
security-review lens as a separate source.

Record the branch, pinned base, scope, comparison range and actual HEAD for each lens.
Identify missing coverage and the verdicts received. Combine and triage in one pass.

Assess each finding against the implementation, its reproduction and the approved intent.
Consolidate duplicates by cause. Preserve source attribution, severity, confidence,
location, evidence, material disagreements and reproduction details. Explain the impact
and attack path for security findings. Distinguish browser defects from missing evidence.
Keep original reports local and redact sensitive material.

Assign stable `F-n` IDs and reuse them across rounds and QA. Record the judgement and
reason, any prior disposition, fix commit, reproduction outcome and remaining risk.
Discard unsupported findings. Fix confirmed in-scope defects and protect inherited work.
Record exclusions, workarounds, deferred decisions and unresolved issues in `summary.md`.
Update the accepted counts before starting fixes.

### Apply review fixes

Create Phase 5 fix tasks for accepted findings. Verify the fixes and recheck each reproduction.
Record commits or verified no-change outcomes, results and remaining issues under their IDs.
Use [the shared problem allowance](../recovery.md#resolve-a-problem). Carry unresolved
findings into readiness without opening new tasks for exhausted problems.

Set `review_fixes_applied=true` for any merged and verified review fix. Set the round's
`severe_fix_merged=true` only for a merged and verified Critical or High fix.
Rerun affected Phase 6 checks and incremental acceptance after changes. Recheck affected
browser flows even when only backend code changed. Use the Phase 6 fix procedure for
new verification failures.
Update `verification.evidence` and disclose remaining gaps.

### Decide whether to review again

After review fixes, post-review verification fixes or QA fixes, compare the integrated
result with the last reviewed HEAD. Record `review_again` and `review_reason`.

- Reopen for verified Critical or High fixes. For other changes, including Medium fixes,
  reopen when behaviour, contracts or security assumptions changed materially or earlier
  conclusions may no longer hold. Use judgement for local, well-understood corrections.
- If neither code reviewer completed, stop with `no code review`. If another review is
  warranted but the effective cap is reached, stop with
  `cap reached`. If none is needed, stop with `no accepted fixes` or `no further review needed`.
  Record `review_again=false` and identify unreviewed changes explicitly.
- Otherwise mark the prior round `review_again=true` with a null `stop_reason`. Clear
  `code_review_complete`, set `phase=code_review` and record the new round. Use `focused`
  for bounded changes, covering fixes since the previous review and their consequences.
  Use `full` for broad or uncertain impact. Supply the prior HEAD, current HEAD, focus and
  prior triage. Save the decision and run the next round.

Save the review path and decision. Record any later QA decision separately in the round report
so the original conclusion stays visible. When finished, clean up reviewers, browser workers
and their recorded terminals through Orca Orchestration and
[resource management](../orca-mechanics.md#70-manage-terminals-and-worktrees).
Set `code_review_complete=true` after the last round and its verification. Continue to
Phase 8, or directly to Phase 9 if QA already finished. Never restart QA after further review.

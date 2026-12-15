## Phase 6: Whole-run verification

Whole-run verification checks the integrated HEAD against the acceptance criteria and decides
whether the change needs stronger review than the plan predicted.

Run the full applicable suite once in `<WT>` after integration and simplification.
For later passes repeat failed and affected checks, broadening the scope when uncertain.

### Run project checks

Run the plan's authorised Install command in `<WT>` before the first check unless setup
already installed the dependencies there. Run it after any later merge that changes a
dependency manifest or lockfile. The command is idempotent.

Run the commands recorded in the plan:

1. Build.
2. Lint.
3. Typecheck.
4. Full test suite.
5. Format check.
6. Every command in the plan's Post-Merge Validation section.

Record the result of every applicable command. Verify every boundary in the plan's Integration
Verification section. Record the evidence for `summary.md`.

### Check acceptance criteria

Read `references/context/acceptance-check.md`. The first pass covers every criterion and constraint.
On later passes let the worker assess the intervening changes against the full criteria.

Supply the existing evidence in `summary.md`. Dispatch `acceptance-check-<PASS>` to the
routed worker in `<WT>` and collect using shared recovery. If unavailable, assess remaining
evidence independently and disclose the missing check. Interrupt if essential work is blocked.

When a report is available, confirm each `not met` and `not verifiable here` entry against the
code before
acting on it. Treat each confirmed `not met` criterion or constraint as a verification failure.
Assess gaps in the intended outcome even when individual criteria pass. Resolve confirmed
gaps through the normal fix workflow. Keep proposed feature extensions outside the run.
Check each reported scope concern against the approved intent, including simplification
changes. Correct confirmed scope violations through a fix task. Protect inherited work and
defer genuine conflicts with the approved outcome under the authority rules.
Carry forward the verdict and evidence outside this pass's scope. Record the evidence for
every criterion and constraint in `summary.md`.

### Decide browser verification

Set `browser_verification.policy` to `run` in `run-state.json` when changed behaviour affects
a browser flow,
including indirectly, when the diff touches components,
pages, layouts, styles, or templates, when a task's verification requirements list a browser
check, or when the visual effect is uncertain. Otherwise set it to
`not_needed`. Browser verification runs in Phase 7 round 1, in parallel with the review lenses.

### Confirm the review policy

Compare the integrated diff and observed failures with the approved `run_complexity`. Planning can
underestimate risk that becomes visible only after implementation.

If the implementation carries more risk than the approved `run_complexity` assumed:

Raise the effective `run_complexity` and recalculate coverage using `references/routing.md`.
Preserve the original plan and all rounds used. Record why coverage increased in the
manifest and summary. Continue within authorised costs. Disclose material coverage gaps
if a limit prevents additional review.

### Fix verification failures

Investigate the cause. Fix confirmed implementation defects through Phase 5 within
[the existing allowance](../recovery.md#resolve-a-problem). Give the worker the failing
scenario, sanitised evidence and expected outcome. Carry forward failed tasks, unavailable
checks and deferred decisions as distinct gaps. Only revisit a failed task when new
evidence makes recovery credible within its remaining allowance.

After fixes, reproduce the failure, rerun affected checks and refresh acceptance evidence.
Proceed to review when every material issue is resolved or explicitly outstanding with its
reason and impact. Preserve `not met` for known failures and `not verified` for uncertainty.

### Record the verification evidence

Update `<RUNDIR>/summary.md` with the implementation decisions so far, the evidence for each
acceptance criterion, every incident, and every unverified gap with its reason. Reviewers and QA
read this file. Record check revisions, scope, results, and report paths in `verification.evidence`
as `references/run-state.md` defines. Save it and start Phase 7 against the integrated HEAD.

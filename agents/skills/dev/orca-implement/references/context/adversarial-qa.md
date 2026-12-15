# Adversarial-QA context

## Load when

Read this file in Phase 8 after creating and verifying the disposable QA worktree.

## Required values

Resolve:

- `{adversarial-qa-skill}` from `references/skill-map.md`;
- `{browser-skill}` from `references/skill-map.md`;
- `<BASE_SHA>`;
- `<QA_HEAD>`;
- `<RUNDIR>` and the assigned `<OUTPUT_DIR>`;
- `<BRIEF_PATH>` and `<PLAN_PATH>` from manifest `artifacts` paths;
- `<REVIEW_PATHS>`: every completed `<RUNDIR>/review/review-r*.md`, one per line.

## Dispatch template

```text
Run /{adversarial-qa-skill} against the current branch and base commit <BASE_SHA>.
Choose experiments that could expose material functional or security defects. Use the
browser when a browser flow is affected, including non-visual behaviour. Report functional
and security coverage independently, with material gaps and the reason for each.

Context:
- <BRIEF_PATH> is the task contract.
- <PLAN_PATH> is the intended design, not proof that the design is correct.
- <RUNDIR>/summary.md holds revision-bound verification results. Treat them as evidence, not proof
  of later changes. Preserve existing finding IDs when a previous finding persists.
- Review findings and fixes so far, treat as evidence:
<REVIEW_PATHS>

Inspect the repository independently. Exclude .agents/orca/orchestration/ because it contains run
bookkeeping. Use /{browser-skill} for browser work. Follow the supplied Browser testing
instructions and pass them to browser subagents. Use the assigned disposable worktree
at verified post-review HEAD <QA_HEAD>. Leave worktree creation and removal to the
coordinator. Save screenshots under <OUTPUT_DIR>/screenshots/.

Do not limit testing to the plan's happy path. Retest paths changed by review fixes and explore
adjacent failure paths that affect the PR result. Stay within the approved scope unless an adjacent
failure directly affects the PR result.

Write the full report to <OUTPUT_DIR>/qa-findings.md. For each finding, include a reproducible
test scenario or screenshot. When no finding holds, still report what you attacked, how you tested
it, and that it held.

The report and screenshots under <OUTPUT_DIR>/ are the only paths you may write outside the
QA worktree. Remove throwaway test files. Before removing a failing test, record its exact scenario
in the finding. Then report completion.
```

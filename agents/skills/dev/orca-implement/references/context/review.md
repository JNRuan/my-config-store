# Review context

## Load when

Read this file at the start of Phase 7. Reuse it for every code-review round.

## Required values

Resolve:

- `<SKILL>`: `{code-review-skill}` for a code reviewer, `{security-review-skill}` for a security
  reviewer, from `references/skill-map.md`;
- `<REPORT>`: `<CODE_REVIEWER>-review-r<ROUND>.md` for a code reviewer,
  `security-<SECURITY_REVIEWER>-review-r<ROUND>.md` for a security reviewer;
- `<HEAD>`, `<SCOPE>`, `<FOCUS>` and `<REVIEW_BASE>`. Use the pinned `BASE_SHA` for a full
  review. For focused review use the last HEAD this lens actually reviewed. If it has
  no usable baseline, give it a full review and record the exception;
- `<RUNDIR>`;
- `<BRIEF_PATH>` and `<PLAN_PATH>` from manifest `artifacts` paths;
- `<ROUND>`;
- `<CODE_REVIEWER>`: the stable code-reviewer label;
- `<SECURITY_REVIEWER>`: the stable security-reviewer label;
- `<PREVIOUS_REVIEW>`: the review of record for the last round in which this lens ran;
- `<PREVIOUS_HEAD>`: the recorded HEAD of the last round in which this lens ran;
- `<ROUND_CONTEXT>`: omit when the lens has no prior report. Otherwise supply
  `<PREVIOUS_REVIEW>` and `<PREVIOUS_HEAD>`. Ask the reviewer to verify earlier fixes,
  reuse IDs for persistent issues and avoid repeating triaged findings without new evidence.

Resolve the comparison base and prior context per lens. All reviewers inspect the same HEAD.

## Dispatch template

```text
Run /<SKILL> and follow its instructions. The skill exists. Do not check for it. Review the current
branch at <HEAD> against base commit <REVIEW_BASE>.
Scope: <SCOPE>. Focus: <FOCUS>. In a focused review, trace the changes into affected
callers, behaviour and security boundaries. In a full review, inspect the whole branch.

Context:
- <BRIEF_PATH> is the task contract: approved requirements, scope, exclusions, and human
  decisions.
- <PLAN_PATH> is the intended design, not proof that the design is correct.
- <RUNDIR>/summary.md and test results are revision-bound evidence, not proof of later changes.
- Preserve existing finding IDs when confirming prior fixes or reporting a persistent finding.
<ROUND_CONTEXT>

Inspect the repository and diff independently. Report implementation defects, and plan defects when
they affect the PR result. Do not expand the task because an unrelated improvement is possible.

Exclude .agents/orca/orchestration/ because it contains run bookkeeping, not the implementation.
Write the full report to <RUNDIR>/scratch/<REPORT>. That report is the only file you may write. Do
not edit code. Then report completion.
```

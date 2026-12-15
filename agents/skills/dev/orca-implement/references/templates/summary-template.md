# Summary template

Write `<RUNDIR>/summary.md` in exactly this shape. The summary is the run narrative. It tells what
happened. The manifest, plan, reviews, and reports hold the detail, so point to them rather than
repeat them. Start it in Phase 0 and add to it as the run proceeds. Complete it before the
final artefact
commit or when the run ends locally. `finished` records that time.

```markdown
---
run: {RUN}
source: {gh-123 | lin-abc-123 | path@<BASE_SHA> | "ad-hoc"}
started: {ISO 8601 UTC}
finished: {ISO 8601 UTC, or pending}
---

# Summary: {title}

## Outcome

Summarise what the branch delivers and the intended PR readiness in one paragraph. For a draft,
lead with the material blockers. Link to `review.html` for approved versus delivered design,
evidence and review coverage. Publication occurs later and is recorded locally.

For `no_change`, explain what already satisfies the approved outcome and cite the verification.

For `interrupted`, leave `finished` pending and record the cause, attempts and next safe action.

For a failed or blocked run: one paragraph giving the status, what the run attempted, and what
failed, then a list of every preserved branch.

## Decisions

Explain significant deviations from the plan, the evidence and consequences.
Reference the recorded decisions instead of repeating them. Link to operational decisions
in the manifest, approved requirements in the brief, `PD-n` decisions and contracts in the
plan, and `PF-n` or `F-n` resolutions in the plan or technical reviews.

- {decision}: {reason}

## Acceptance criteria and constraints

One row per criterion and constraint in the plan. Result is `verified`, `not met`, or
`not verified`. Evidence is a command and its result, a test name, a screenshot path, or
`path:line`, with the checked code revision and scope. Distinguish executed checks from static
inspection. Link `verification.evidence` entries and preserve earlier results' actual revisions.
For `not verified`, give the reason instead.

| AC   | Result   | Evidence               |
|------|----------|------------------------|
| AC-1 | {result} | {evidence, or reason}  |
| C-1  | {result} | {evidence, or reason}  |

## Incidents

Each incident in order: what happened, what the coordinator did, and its effect on the run. Include
resumptions and reconciliations before the delivery snapshot.

## Lessons

Friction or incidents that a change to this skill, its routing, or its templates would prevent, each
with the evidence.

## Remaining

Every unverified or unfixed item and its reason, linked by stable finding ID where applicable.
Distinguish deferred work, accepted risk, and workarounds from verified fixes. Write `none` when
nothing remains.
```

## Phase 3: Plan

### Step 1: Set the plan-review tier

1. Classify `plan_review_tier` from the requirements and scout evidence. Use the rubric in
   `references/routing.md`.
2. Record the tier in `run-state.json`.

The tier selects the planner panel.

### Step 2: Draft the plan

Read `references/context/planner.md`. Start the routed planner panel from `references/routing.md`.

#### Prepare the planner brief

Write `<RUNDIR>/scratch/planner-brief.md` as `references/context/planner.md` describes. Every
planner reads that one file.

#### Dispatch and collect planners

Dispatch one `plan-draft-<P>` task per planner, confirm delivery and collect. Use shared worker
recovery. Record missing drafts and their effect on planning.

After collection:

- With two drafts, assess both.
- With one draft, use it as the base.
- With no usable draft, recover the assignment or interrupt the run.

#### Build the final plan

Assess and combine the drafts as `references/context/planner.md` describes. Write one coherent
`<PLAN_PATH>` that covers `references/templates/plan-template.md`, with stable anchors and
faithful use of the supplied designs.

### Step 3: Fact-check the plan

Read `references/context/plan-fact-check.md`. Resolve a unique `<CHECK>` for this pass, initially
`initial`, and dispatch `plan-fact-check-<CHECK>`. Collect using shared recovery. If unavailable,
verify the claims yourself and record the missing fact-check in `summary.md`.

Correct every reported mismatch before critique. On later revisions, scope the check to changed
claims and use a new check label, such as `r2-final`, so earlier reports and task identities
survive.

### Step 4: Critique the plan

Read `references/context/plan-critic.md`. Use one independent critic from `references/routing.md`.
Number rounds consecutively across the run, including later revisions.

1. Set `<ROUND>` to the next plan-review round number. Copy the fact-checked plan to
   `<RUNDIR>/scratch/plan-pre-critique-r<ROUND>.html` and record its document and asset digests,
   the round's trigger, and the current `<WT>` HEAD in `plan_review.rounds`.
2. Record `expected_critics=1`. Dispatch `plan-critique-<M>-r<ROUND>` against the
   unchanged plan. Confirm delivery and collect the report before editing.
3. If the critic remains unavailable after recovery, record `critic unavailable` and
   the missing coverage in the plan and manifest. Save the round's output digests,
   increment `rounds_run`, clean up and proceed to Finish plan critique. Require explicit
   acceptance of the gap at the plan gate.
4. Triage every finding on its evidence. Give it a stable `PF-n` ID, retain that ID across rounds,
   and record its source, evidence, disposition, and resolution in the plan's Decisions section.
   Link any affected `PD-n` decision. Critic verdicts are evidence rather than approval.
5. Apply accepted changes. Record accepted counts, whether the plan changed, whether features,
   approach, proposed fixes, contracts, scope, or safety assumptions changed materially, and why.
6. Fact-check changed repository claims through Step 3, scoped against this round's snapshot.
   Include any corrections from that check when assessing material change. Save the output
   document and asset digests and update `rounds_run` and the manifest.
7. Clean up the round's workers through Orca Orchestration and their recorded terminals through
   [Manage terminals and worktrees](../orca-mechanics.md#70-manage-terminals-and-worktrees).
8. If the revision materially changed features, approach, proposed fixes, contracts, scope, or
   safety assumptions, run another round against that revision. This includes changes made to fix
   the critic's own findings. Wording and presentation changes alone do not trigger another round.
   Otherwise record `critique complete` and finish critique.

Stop when another critique is unlikely to change the decision. Adjudicate repeated
disagreements against the evidence. Explain unresolved trade-offs and missing coverage
at the existing plan gate. Preserve any explicit human acceptance of a missing critic.

#### Finish plan critique

1. Assess `run_complexity` from the reviewed plan. It may differ from `plan_review_tier`.
2. Set the code-review cap and QA policy from `references/routing.md` in the plan's metadata,
   Review Policy, and `run-state.json`. Keep the original plan-review tier and round history.
3. If this finalisation itself changes the substantive approach or proposed fixes, fact-check the
   changed claims and return to Step 4. Otherwise update the manifest and start Phase 4.

## Phase 4: Plan gate

Run this phase for every plan before implementation. The human approves the scope, approach,
significant constraints and human-owned decisions. Identify which proposed implementation
choices can adapt. Show the initial review policy, outstanding assumptions and any limits
on cost, repository setup or external effects.

Confirm authority for the selected repository, run branch, PR target, normal push,
ready or draft PR, optional comment, approved checks and necessary setup. Resolve missing
authority here. Carry explicit restrictions into every affected assignment.

Use [capture and record](../run-state.md#artefacts-and-approvals) for this gate.
Present `<PLAN_PATH>` through the mapped `{human-review-skill}`. Use local-page review for HTML
and document review for retained legacy Markdown. Link to the approved brief and identify the
plan-review tier, critic rounds and outcome, missing lenses, final run complexity, code-review cap,
QA policy, and every open assumption.

Run the mapped skill's review loop and address every unresolved comment. Verify new or changed
repository claims before presenting a revised plan. Material changes to features, approach,
proposed fixes, contracts, scope, or safety assumptions return through Phase 3 Step 4. Wording-only
changes need renewed human approval but no further critique. Changes to the approved task contract
first return to Phase 2.

Verify the submitted snapshot still matches the reviewed material. A completed round with no
comments approves the exact page and referenced assets presented. Record
its receipt as `references/run-state.md` defines, including the approved brief revision. If the
review skill is unavailable, require explicit conversational approval and record that evidence.
Critic verdicts, silence, an empty unrelated session, and an unfinished round are not approval.

Confirm both receipts still match the current documents and assets. Update the manifest and begin
autonomous execution. An explicit rejection or cancellation runs the abort routine with status
`blocked`.

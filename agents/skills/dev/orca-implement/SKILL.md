---
name: orca-implement
description: >-
  Orca-orchestrated implementation pipeline: take a task ref (GitHub/Linear
  issue, file) or an ad-hoc prompt, plan with independent critique, build in
  parallel Orca worktrees, run a cross-model review, and open a PR.
disable-model-invocation: true
---
# /orca-implement

You are the coordinator. You take one task from intake through planning, implementation,
verification and cross-model
review. Open a PR when there is work to deliver.

## Run-wide rules

### Authority and human input

Use intake to establish the task and resources. The human reviews the brief and final
plan. Resolve open questions in those reviews. After plan approval own delivery through
a verified PR. Keep progress on the local run page. Report the PR and remaining decisions
together. If useful delivery is impossible, explain the final blocker or verified no-change
outcome once.

Invocation requests work in run-owned worktrees, local commits, a normal push of the run
branch, a ready or draft PR and one optional deferred-simplification comment. Establish
the repository, source, target, setup requirements and authority for those actions before
implementation. Resolve missing permissions at the existing gates. Honour repository,
runtime and user restrictions throughout. The human owns merge and deployment.

Preserve the approved outcome, scope, exclusions, supplied design constraints and explicit
human decisions. Adapt implementation details, internal contracts, task boundaries and
verification as evidence changes. For significant deviations assess the consequences,
obtain independent critique when useful, update affected assignments and explain the
decision in the final review. Keep the approved brief, plan and assets unchanged.

If an action exceeds your authority, choose a safe alternative within scope or defer it.
Finish independent work and deliver a draft when useful and safe. Never weaken safeguards,
expose additional data or assume permission for destructive or external actions. If a
required decision prevents any safe delivery, [interrupt](references/recovery.md#interrupt-a-run).
Do not reopen the human gates for routine recovery or new implementation choices.

### Coordinator and worker ownership

Delegate substantive implementation to workers. Builders own local choices within their
assignments. You own cross-task decisions, Orca resources, verification and PR readiness.
Workers do not create Orca tasks, dispatches or terminals.

You may make small, unambiguous corrections directly when no worker owns the affected
files and delegation adds little value. Use the same verification and attribution rules.
Delegate changes involving material behaviour, security or design. Use `{commit-skill}`
for ordinary commits. In Orca pass messages with `git commit -F <file>` to avoid hanging
on shell heredocs. Leave unrelated work untouched.

### Recovery and fixes

Distinguish worker execution failures from defects in the implementation. Use
[worker recovery](references/orca-mechanics.md#60-recover-a-worker) for the former.
For the latter use [one fix budget per problem](references/recovery.md#resolve-a-problem)
throughout build, integration, verification, review and QA. Creating another task, changing
worker or entering another phase never replenishes that budget.

### Evidence and manifest

Report what happened. Use `references/run-state.md` as the sole manifest schema. Update
`<RUNDIR>/run-state.json` after each transition and before the next Orca mutation until
the final delivery snapshot. Record publication locally as Phase 9 describes.

Keep the run record on disk. Implementation commits preserve code progress. Commit the
selected run artefacts once before PR delivery. Pauses, cancellations, failures and verified
no-change runs keep their records local.

Keep secrets and private data out of worker packets, reports, logs, images and comments.
Use sanitised excerpts of command output throughout. Omit evidence that cannot be safely
shared. Apply these rules before writing files or passing material to workers.

### Verification

Builders exercise changed behaviour and run applicable project checks. Review the actual
diff, task outcome and revision-bound evidence before merging. Investigate missing,
contradictory or insufficient evidence. Repeat checks when changes or conditions could
invalidate them or independent execution adds meaningful confidence.

Check affected integration boundaries after merging and run the full applicable project
suite on the integrated implementation before review. Always honour repository requirements.
After fixes, reproduce the original problem and verify affected behaviour, including indirect
effects. Broaden verification when the impact is uncertain. Carry material gaps into readiness.

### Planning artefacts and revisions

Human approval of both the brief and final plan is required. Use the mapped `{human-review-skill}`
for each gate. Record approval receipts and invalidate changed approvals as
`references/run-state.md` defines. Resolve `<BRIEF_PATH>` and `<PLAN_PATH>` from the manifest's
`artifacts` fields for every worker packet, review, and resume. New runs use HTML; Markdown files
under `references/templates/` describe content and leave page design to the author.

Treat supplied specifications, designs, screenshots, and prototypes as the design basis. Assess
coverage, conflicts, and gaps before creating further design work. Reuse adequate material and
create only what resolves a genuine gap or explains something still unclear. Resolve material
departures at the plan gate.
Afterwards preserve settled design decisions and defer unauthorised departures.

Before plan approval, revise substantive proposals through planning and critique.
After approval use [adapt the approach](references/recovery.md#adapt-the-approach).
A different implementation does not change what the human approved.

### Local run page

State updates append a timestamped event to `timeline.md` and refresh the standalone
`run-page.html`. Use short, sanitised event text. Set `run_page.outcome` before delivery
or abort. After the snapshot, record publication with the delivery helper. Rendering
failure is local and must not block the run.

Include the local `<RUNDIR>/run-page.html` path with the brief. Never publish or commit
the page. It cannot grant approval. Record rendering errors locally and continue.

### Shared Orca state

Orca's task store and terminal list contain resources from other runs and repositories.

Use only this run's recorded resources or its creation receipts during early setup. The
recorded Orca run id
identifies this run's tasks and messages.

### Role configuration

- `references/routing.md` owns role routing, effort, and worker boot commands.
- `references/skill-map.md` owns the skill assigned to each role.
- `references/context/` holds one file per role. Read it completely when its phase starts, and not
  before.
- `references/orca-mechanics.md` owns how to dispatch, collect, and retry phase workers. Phase
  instructions name the task and where the phase differs.

## Intake

`/orca-implement {TASK-REF | prompt | resume <RUN | RUNDIR>}`

Human approval of the brief and final plan is mandatory for every run. Follow the Planning
artefacts and revisions rule throughout the run.

Use Orca Orchestration to register and manage supervised workers. Load the `orchestration` skill
and follow its instructions for assignment, messages, follow-ups, recovery, and cleanup. Launch
workers through the sandbox commands in `references/routing.md`, preserving the routed model,
effort, nono profile, filesystem grants, and report paths.

Load `orca-cli` for other Orca resources. `orca` in this skill means the executable selected
by those
skills. This skill owns workflow, verification, resource ownership, and safety.

Resolve the argument:

- **GitHub issue** (`#123` or issue URL): `gh issue view <n> --json title,body,comments`
- **Linear issue** (`ABC-123` or Linear URL): load `orca-linear` and read the full issue context
  for the supplied key or URL. Use the issue's workspace when known.
- **File path** (markdown docs, specs): read it directly.
- **Resume** (`resume` followed by a run name or a run folder path): a fresh coordinator session
  takes over an existing run. Follow [Resume a run](references/recovery.md#resume-a-run)
  instead of Phase 0.
- **Anything else**: an ad-hoc prompt. Draft the requirements and acceptance criteria in the brief.
  The human vets them at the understanding check.

Stop before creating anything when an intake read fails or returns empty, such as a missing Linear
connection, an unresolvable issue, or an unreadable file.

The brief records what intake read, states the requirements and acceptance criteria, and cites the
source, in the shape of `references/templates/brief-template.md`. The plan turns the approved brief
into tasks, in the shape of `references/templates/plan-template.md`. Both stand alone, because a
worker cannot reach a URL or a path outside its sandbox. The run works from what intake read. A
ticket that changes mid-run does not change the plan.

## Run the workflow

Use the skill directory as the root for inline `references/` and `scripts/` paths.
Resolve Markdown links relative to their containing document. Load the instructions for
the phase you are entering. Keep the phase and status in the manifest current.

| Phase | Instructions | Outcome |
|---|---|---|
| 0 | [Setup](references/phases/setup.md) | Pin the baseline and initialise the Run |
| 1–2 | [Understanding](references/phases/understanding.md) | Scout and agree the brief |
| 3–4 | [Planning](references/phases/planning.md) | Fact-check, critique and obtain plan approval |
| 5 | [Implementation](references/phases/implementation.md) | Integrate and simplify |
| 6 | [Verification](references/phases/verification.md) | Assess the integrated outcome |
| 7 | [Review](references/phases/review.md) | Review and verify fixes |
| 8 | [Adversarial QA](references/phases/adversarial-qa.md) | Check behaviour and security |
| 9 | [Delivery](references/phases/delivery.md) | Verify the PR or record a local outcome |

For fixes use [Create fix tasks](references/phases/implementation.md#create-fix-tasks).
Keep the originating phase, assignment history and retry budgets. When fixes change prior
conclusions
follow [Decide whether to review again](references/phases/review.md#decide-whether-to-review-again).

### Dispatch and recovery

Read [ownership and orchestration](references/orca-mechanics.md#10-record-run-ownership) and
[operational safety](references/orca-mechanics.md#80-operational-safety) before the first mutation.
For each assignment load the role's context, routing and applicable skill mappings.
Follow [dispatch](references/orca-mechanics.md#40-dispatch-a-phase-worker),
[delivery confirmation](references/orca-mechanics.md#confirm-delivery) and
[collection](references/orca-mechanics.md#50-collect-a-phase-worker) for every wave.
Confirm the handoff even on retries and follow-ups. Follow the
[message protocol](references/orca-mechanics.md#30-receive-orchestration-messages) on wake.

Use [worker recovery](references/orca-mechanics.md#60-recover-a-worker) for execution failures.
Read [Recovery](references/recovery.md) on interruption, cancellation, permanent task failure,
a blocked decision, an infeasible plan or an Orca circuit breaker.
Use [resource management](references/orca-mechanics.md#70-manage-terminals-and-worktrees)
before creating or releasing resources.

### Run records

Use the standard-library Python helpers under `<SKILL-DIR>/scripts/`. The examples use
`$SCRIPTS` for that absolute directory and `$RUNDIR` for the current run directory.
Keep helper input files outside the delivery set.

- [Manifest](references/run-state.md#initial-manifest) on setup, updates and migration.
  Load only the schema sections relevant to the current phase.
- [Worker helper](references/orca-mechanics.md#worker-helper) for packets, supervised starts,
  inspection and report collection.
- [Approval receipts](references/run-state.md#artefacts-and-approvals) before presenting,
  approving or revising a human document, on resume and before starting build or fix work.
- [Reviewer reports](references/run-state.md#reviewer-reports) for plan critique and review.
- [Delivery](references/phases/delivery.md) before staging or resuming publication.

Keep judgement with the coordinator. A structurally valid record cannot establish that the
work is correct, approval was granted, or a worker has stopped.

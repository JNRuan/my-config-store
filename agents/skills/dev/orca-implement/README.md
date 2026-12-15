# `orca-implement`

`orca-implement` is a skill for **Claude Code and Codex** that orchestrates implementation work
through [Orca's CLI](https://github.com/stablyai/orca).

It takes a GitHub issue, Linear issue, specification, or prompt through planning, implementation,
verification, review, and optional adversarial QA, then opens a pull request when there is a change to deliver.

This repository contains the skill. [Orca](https://github.com/stablyai/orca) is the external
orchestration runtime and CLI it uses.

## Invoke the skill

Invoke the skill with:

```text
/orca-implement {TASK-REF | prompt | resume <RUN | RUNDIR>}
```

Examples:

```text
/orca-implement #123
/orca-implement ABC-123
/orca-implement .orchestrator/specs/SPEC-APP-AUTH/001-authentication.md
/orca-implement Add CSV export to the reports page
/orca-implement resume 20260720-0003-spec-0-5-0
```

A general request to implement, fix, or build something does **not** trigger the skill. Use
`/orca-implement` when you want this full Orca-backed pipeline. `resume` hands an existing run to a
fresh coordinator session, which reconciles local records with Git, Orca and any existing PR.

## What it does

[`references/routing.md`](./references/routing.md) is the only source for model and effort
assignments. This README describes roles and phases without repeating them.

1. **Intake**: loads the Orca guides and reads the task source.
2. **Setup**: settles the role of the current branch, pins the base, adopts the current Orca
   worktree or creates one, and initialises the manifest. Reviews include inherited commits.
   Scope checks and simplification use the starting revision to isolate work added by the run.
   Rebasing or updating from the target branch stays outside this workflow.
3. **Scout**: sends routed read-only workers to inspect the affected code and project practices.
4. **Brief approval**: presents `plan/brief.html` and all known questions through the mapped human
   review interface, then records approval of the exact document and referenced assets.
5. **Plan**: drafts and fact-checks `plan/plan.html`, then runs two independent critics per round.
   Material changes to features, approach, proposed fixes, contracts, scope, or safety assumptions
   trigger another round, including changes addressing the critics' own findings. Fact-check changed
   claims after revisions. Wording changes alone do not trigger another round.
6. **Plan approval**: resolves human feedback and obtains approval of the final plan and referenced
   assets before implementation. Material revisions return through critique before approval.
7. **Build**: registers the build tasks and their dependencies, then dispatches workers as
   dependencies are verified and finalised.
8. **Verify and integrate**: releases dependants after a verified merge or a verified `no_change`.
   A worker then runs `simplify-code` in apply mode on the run's changes, preserving approved
   behaviour and contracts. Worthwhile deferred suggestions go into one optional PR comment.
9. **Whole-run verification**: runs the project checks, sends a routed read-only worker to verify
   every acceptance criterion, turns unmet criteria into fix tasks, and records any remaining gaps.
   Later passes assess direct and indirect effects and revisit uncertain evidence.
10. **Review**: runs the routed code and security review lenses, with browser verification in
    parallel in the first round. A later round runs only after a Critical or High fix, up to the
    approved cap. It confirms the previous round's fixes and reports only new findings.
11. **Final adversarial QA**: runs once when the routing policy requires it, then verifies accepted
    fixes.
12. **PR**: cleans up, judges readiness, commits the selected artefacts once, then uses
    `pr-create` to publish only the run branch and verify the PR. No commits or pushes follow.

If the approved outcome already holds and the branch has no implementation changes to deliver,
the run finishes locally as `no_change`. Inherited branch changes still qualify for delivery.

The human approves both the brief and final plan, then the coordinator runs autonomously.
Material changes to the approved plan return through critique and human approval before affected
work proceeds. It also pauses for critical decisions or recovery authorisation required by Orca
Orchestration. Material outstanding work or uncertainty warrants a draft PR that explains why.
A missing worker alone does not decide readiness.

Supplied specifications and designs are the design basis. The coordinator assesses coverage and gaps,
reuses adequate diagrams and screenshots, and creates further design work only where needed. Both
HTML authoring templates call for useful visuals and preserve supplied-design provenance. Their
Markdown files describe required content while leaving page layout to the author. Worker tasks and
reports stay in Markdown. There is no separate `proposal.html`.

Approval receipts identify the exact documents and asset revisions. Changed artefacts need renewed
approval; verification and review records identify the code actually checked. Stable decision and
finding IDs preserve reasoning and resolutions across rounds.

## Requirements

Run `/orca-implement` inside Orca.

The environment must provide:

- every worker and coordinator skill mapped in
  [`references/skill-map.md`](./references/skill-map.md);
- the worker runtimes, sandbox profiles, and launch commands required by
  [`references/routing.md`](./references/routing.md);
- GitHub tooling for GitHub intake and PR creation;
- the bundled Orca `orchestration` and `orca-cli` guides, plus `orca-linear` and a connected
  Linear workspace for Linear intake.

Browser verification and QA use visible Orca browser panes with isolated test profiles.
When unavailable, workers report the coverage gap and continue useful code-level checks.

Install Orca from its [official repository](https://github.com/stablyai/orca). The upstream project
documents desktop downloads and package-manager installation, including:

```bash
brew install --cask stablyai/orca/orca
```

## Orca CLI contract

The coordinator uses Orca Orchestration through the `orchestration` skill for supervised workers,
including assignment, messages, follow-ups, recovery, and cleanup. It uses `orca-cli` for other Orca
resources. These skills own CLI mechanics; this pipeline owns workflow and verification policy.
Workers launch through the nono sandbox commands in `references/routing.md` before registration
with Orca Orchestration. The coordinator registers custom terminals, follows Orca's release
instructions and preserves sandbox settings for follow-ups. Worktrees inherit repository setup
policy after the coordinator checks the setup scripts.

Builders and QA request read access to the shared record and write access to a dedicated
output directory. A broader grant in a nono profile still applies. The coordinator collects
their reports and screenshots. The local status page shows every plan critique and counts
usable reviewer reports separately from QA verdicts.

This README does not duplicate CLI syntax. See
[`references/orca-mechanics.md`](./references/orca-mechanics.md) for the pipeline's ownership,
dispatch, collection, and cleanup rules.

## Run artifacts

Each run keeps its artifacts inside the integration worktree at:

```text
<WT-PATH>/.agents/orca/orchestration/<RUN>/
```

The coordinator keeps the record local until delivery. Implementation commits preserve code
progress. Keep the integration worktree for recovery. Paused, failed and cancelled runs leave
their records on disk when setup reached manifest creation.

One final commit before publication contains:

- `run-state.json`, the delivery snapshot including approvals, revisions and cleanup
- the approved `plan/brief.html` and `plan/plan.html` with selected `plan/assets/`
- `review.html`, the final comparison of approved and delivered behaviour
- `review/`, the completed round reviews and QA review when available
- `summary.md`, the outcome, evidence, readiness decision and remaining work

Keep `tasks/`, `timeline.md`, `run-page.html`, raw `screenshots/` and `scratch/` local.
Sanitise evidence before recording it. The local status page renders from the manifest,
timeline and verified PR receipt in `scratch/publication.json`. It is never published.
The committed snapshot stays at `ready_for_pr` even after publication. Resume checks Git
and GitHub before retrying any interrupted publication step.

The integration worktree and run branch remain available for inspection. The coordinator removes task
and QA worktrees using only the ids recorded in the manifest.

## References

- [`SKILL.md`](./SKILL.md), the complete pipeline and safety rules
- [`references/routing.md`](./references/routing.md), model routing, complexity tiers, and worker
  boot recipes
- [`references/skill-map.md`](./references/skill-map.md), the skill each role invokes
- [`references/templates/`](./references/templates/), HTML authoring guidance for the brief, plan,
  and final review, plus Markdown agent-task and summary formats
- [`references/context/`](./references/context/), role contexts and dispatch templates loaded by
  phase
- [`references/run-state.md`](./references/run-state.md), the manifest schema and lifecycle states
- [`references/orca-mechanics.md`](./references/orca-mechanics.md), shared Orca dispatch,
  collection, recovery, and resource rules
- [Orca on GitHub](https://github.com/stablyai/orca), the external CLI and runtime

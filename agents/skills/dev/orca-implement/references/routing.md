# Routing and worker boot

**Concurrency cap**: 5 builders. Workers' native subagents do not count.

## Coordinator-relative roles

These roles follow the runtime that runs `/orca-implement`.


| Role        | Claude coordinator   | Codex coordinator    | Effort (Claude / Codex) | Notes                                                                                    |
| ----------- | -------------------- | -------------------- | ----------------------- | ---------------------------------------------------------------------------------------- |
| Coordinator | the invoking session | the invoking session | session / session       | never writes implementation code; trivial-fix and trivial-merge-conflict exceptions only |


Worker-invoked skills own the routing of any subagents they spawn.

## Pinned roles

Identical regardless of coordinator.


| Role                          | Runtime / model                                                                                                         | Effort (Claude / Codex) | Fallback                                                                           | Notes                                                                                                                                                                                                        |
| ----------------------------- | ----------------------------------------------------------------------------------------------------------------------- | ----------------------- | ---------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Scouts                        | Codex `gpt-6-luna`                                                                                                      | `high`                  | —                                                                                  | read-only; Orca terminals in `<WT>`; one report per lens                                                                                                                                                     |
| Plan fact check               | Codex `gpt-6.2-sol`                                                                                                     | `medium`                | —                                                                                  | read-only; Orca terminal in `<WT>`; verifies checkable plan claims only; runs before critique and for changed claims after revisions                                                                         |
| Acceptance check              | Codex `gpt-6.2-sol`                                                                                                     | `high`                  | `Claude opus` at `high`                                                            | read-only; Orca terminal in `<WT>`; verifies each acceptance criterion against the integrated HEAD; one report per pass                                                                                      |
| Browser verification          | Codex `gpt-6.2-sol`                                                                                                     | `medium`                | —                                                                                  | Orca terminal in `<WT>`; boot with `-c 'service_tier="fast"'`; Phase 7 round 1 and scoped reruns; visible Orca browser pane                                                                                  |
| Planner, `low`/`medium` tier  | Claude `opus`                                                                                                           | `high`                  | coordinator drafts the plan                                                        | single planner; a complete plan from the brief; writes only its own draft file                                                                                                                               |
| Planners, `high`/`xhigh` tier | Claude `opus` + Codex `gpt-6.2-sol`                                                                                     | `high` all              | continue with the surviving planner                                                | independent complete plans from the brief; each writes only its own draft file                                                                                                                               |
| Plan critics                  | Claude `fable` + Codex `gpt-6.2-astra`                                                                                  | `high` all              | continue with the surviving critic                                                 | both each round; repeat after material plan changes per Phase 3; critique adversarially; read-only by instruction                                                                                            |
| Builder, `low` complexity     | Claude `opus`                                                                                                           | `medium`                | `Codex gpt-6.2-sol` at `medium`                                                    |                                                                                                                                                                                                              |
| Builder, `medium`             | Claude `opus`                                                                                                           | `medium`                | `Codex gpt-6.2-sol` at `medium`                                                    | default builder                                                                                                                                                                                              |
| Builder, `high`               | Claude `opus`                                                                                                           | `high`                  | `Codex gpt-6.2-sol` at `high`                                                      | many-file or mechanically hard, but fully specified by plan + contracts                                                                                                                                      |
| Builder, `xhigh`              | Claude `fable`                                                                                                          | `high`                  | `Codex gpt-6.2-astra` at `high`                                                    | the remaining reasoning is the risk: see the task complexity rubric                                                                                                                                          |
| Simplify | Claude `opus` | `medium` | none | One task after the build. Apply the mapped simplification skill within the approved scope. |
| Code reviewers                | Claude `opus` + Codex `gpt-6.2-sol`                                                                                     | `high` / `high`         | `Claude fable` for `opus`; `Codex gpt-6.2-astra` for `gpt-6.2-sol`; both at `high` | both each round; round cap from `run_complexity`                                                                                                                                                             |
| Security reviewers            | Claude `fable` + Codex `gpt-6.2-astra`                                                                                  | `high` / `high`         | `Claude opus` for `fable`; `Codex gpt-6.2-sol` for `gpt-6.2-astra`; both at `high` | `medium` and above only; both in round 1, dispatched alongside the code reviewers; later rounds only on the Phase 7 security trigger; each runs the mapped security-review skill (`references/skill-map.md`) |
| Adversarial QA                | Cross-model to the builder of the highest-complexity merged task: Claude → Codex `gpt-6.2-astra`; Codex → Claude `opus` | `high` / `high`         | `Claude fable` for `opus`; `Codex gpt-6.2-sol` for `gpt-6.2-astra`; both at `high` | `medium`/`high`/`xhigh` runs only; runs once after all code-review rounds and fixes; disposable worktree, branch never merged                                                                                |


If a worker fails to boot or run, use the listed fallback model and effort.

Classify every fix with the task-complexity rubric and route it through the matching builder row,
including that row's fallback.

## Review tiers and depth

Review depth uses two assessments of aggregate risk. Consider affected area, coupling, novelty,
failure impact, and observability.

Classify `plan_review_tier` after the understanding check. It controls the drafting mode.

Classify `run_complexity` from the reviewed plan. It controls code-review depth and QA. It may be
higher or lower than `plan_review_tier`.

Both are independent of per-task builder complexity.


| Tier     | Typical run shape                                                                                             | Code-review rounds when used as `run_complexity` | Security review from `run_complexity`      | Adversarial QA from `run_complexity` |
| -------- | ------------------------------------------------------------------------------------------------------------- | ------------------------------------------------ | ------------------------------------------ | ------------------------------------ |
| `low`    | narrow, localised, established pattern, low-impact failure, strong existing coverage                          | 1                                                | no                                         | no                                   |
| `medium` | several files or one subsystem, ordinary cross-layer interaction, moderate blast radius                       | 2                                                | with code review: round 1, then on trigger | yes, after code review               |
| `high`   | broad or highly coupled change, important state or user-flow risk, weak observability, or high failure impact | 3                                                | with code review: round 1, then on trigger | yes, after code review               |
| `xhigh`  | systemic or novel change with subtle invariants, architectural consequences, or severe failure impact         | 5                                                | with code review: round 1, then on trigger | yes, after code review               |


This table is the sole tier-to-policy mapping. Auth/authz, payments, destructive data migration,
security-critical logic, and concurrency or consistency primitives are never below `high`.

## Task complexity and builder routing

Classify each task after drafting the plan. Task complexity is what remains for the builder once the
plan pins contracts, constraints, and relevant-code pointers. If planning removed the judgement, the
tier drops.


| Tier     | What remains for the builder        | Typical signals                                                                                                                                                                                                                                                                                                                                                                                                |
| -------- | ----------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `low`    | Execute a near-dictated diff        | the solution is already clear, with one or two trivial touchpoints: renames, formatting, config/copy changes, plumbing a field through an existing pipeline, a change spelled out that needs no interpretation                                                                                                                                                                                                 |
| `medium` | Local decisions inside one area     | one module or layer, established conventions; more modules only when the changes are simple with a small blast radius: a new endpoint or component following existing shapes, a bugfix needing investigation within one subsystem; changes stay behind existing interfaces; moving a contract other modules depend on means `high` or above                                                                    |
| `high`   | Heavy execution, routine reasoning  | crosses module or layer boundaries with substantial changes on each side, but the plan pins every decision: cross-layer features against pinned contracts, mechanical migrations, specified algorithms with a wide but enumerable blast radius; the hard part is volume, sequencing, and consistency, not invention                                                                                            |
| `xhigh`  | The remaining reasoning is the risk | the plan cannot pin the hard part, because correctness depends on sustained, subtle reasoning during implementation: concurrency and consistency invariants, complex algorithms or complex state, security-critical logic, contract or schema changes that propagate to consumers, novel abstractions others build on, refactors whose "how" only emerges mid-implementation, ambiguity that survives planning |


Rules:

- The hardest remaining part sets the tier, not the amount of code. A 30-file mechanical rename is
  `high`; a one-file lock-ordering change can be `xhigh`.
- When two adjacent tiers up to `high` both appear plausible, choose the higher. The cost is only
  effort.
- Between `high` and `xhigh`, ask whether more planning would make the work routine. If so, pin the
  decision and use `high`.
- Use `xhigh` when difficult reasoning or ambiguity remains during implementation.
- Apply two tie-break tests:
  1. Would two competent developers produce much the same diff? If yes, use `high`.
  2. Would a mistake fail loudly in build, tests, or review, or could it reach the PR silently? A
     silent failure points to `xhigh`.
- Auth/authz, payments, destructive data migration, security-critical logic, and concurrency or
  consistency primitives: never below `high`. Use `xhigh` when the approach is not pinned.
- `xhigh` judgement operates within the approved brief. Settle a critical decision, an off-brief
  security-posture change or destructive operation, at the understanding check, or pause for it as
  SKILL.md's Human touchpoints rule describes. Never delegate it to a builder.
- Split a task that reads `xhigh` because it mixes concerns. Concentrate the judgement in one
  `xhigh` task so the remainder drops to `high` or below.

## Worker boot

Launch every worker through the sandbox commands below, preserving the required nono profile
and filesystem grants. Use Orca Orchestration to register and manage the sandboxed worker.
Load the `orchestration` skill for worker assignment, messages, follow-ups, recovery, and cleanup.
Do not substitute Orca's normal agent launch or an agent's built-in sandbox for these commands.

Apply these requirements to every process started for follow-ups, retries, or resume. Continue an
existing worker only through operations that preserve its sandbox. If an operation can automatically
reopen a worker outside nono, assign the work to a terminal launched through these commands instead.
A liveness check alone does not make automatic reopening safe. Resolve uncertain liveness through
Orca Orchestration before launching a replacement.

- Substitute model and effort from the tables. Title each terminal `<role>:<slug>`.
- The `nclaude` and `ncodex` aliases run workers through the `my-claude` and `my-codex` nono
  profiles. The outer nono sandbox controls network and filesystem access.
- Codex's sandbox cannot nest inside nono. Pass `--sandbox danger-full-access` to each Codex worker
  command. Do not set it in machine configuration.
- Workers in `<WT>` use the aliases. For each builder or QA assignment, create a dedicated
  `<OUTPUT_DIR>` under `<RUNDIR>/scratch/outputs/` before launch. Record the path as `output_dir`
  on the task or QA record. Give the worker the absolute path and create its QA screenshot
  subdirectory when applicable. Collect only that assignment's outputs, preserving prior reports
  before replacement. Use a fresh directory for a replacement worker.
- Request read access to the shared run directory and write access to the assigned output
  directory. These grants cannot narrow broader permissions in the chosen nono profile.
  Codex's `--add-dir` does not enforce the filesystem boundary.

**Claude in `<WT>`** (planner, critic, reviewer, acceptance check):

```bash
nclaude --model <opus|fable> --effort <effort> --permission-mode bypassPermissions
```

**Claude in a task or QA worktree** (builder, fix, QA):

```bash
nono run --profile my-claude --allow-cwd --allow-gpu \
  --read "<RUNDIR>" --allow "<OUTPUT_DIR>" -- \
  claude --model <opus|fable> --effort <effort> --permission-mode bypassPermissions
```

**Codex in `<WT>`** (scout, plan fact check, planner, critic, reviewer, acceptance check, browser
verification):

```bash
ncodex --model <gpt-6-luna|gpt-6.2-astra|gpt-6.2-sol> -c 'model_reasoning_effort="<effort>"' \
  --sandbox danger-full-access --ask-for-approval never
```

**Codex in a task or QA worktree** (builder, fix, QA):

```bash
nono run --profile my-codex --allow-cwd --allow-gpu \
  --read "<RUNDIR>" --allow "<OUTPUT_DIR>" -- \
  codex --model <gpt-6.2-astra|gpt-6.2-sol> -c 'model_reasoning_effort="<effort>"' \
  --sandbox danger-full-access --add-dir "<OUTPUT_DIR>" --ask-for-approval never
```


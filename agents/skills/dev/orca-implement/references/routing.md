# Routing and worker boot

Use up to five concurrent builders. Reduce concurrency for shared resources, dependency
boundaries, setup costs or contention. Workers' native subagents do not count.

## Worker assignments

The invoking session coordinates. Workers' own skills route their native subagents.
Use the same assignments with either coordinator runtime.

| Role | Model | Effort |
|---|---|---|
| Discovery scout | Codex `gpt-6-luna` | medium |
| Comprehension and test coverage scouts | Codex `gpt-6.2-sol` | medium |
| Additional scouts | Coordinator chooses for the assignment | medium |
| Plan fact check | Codex `gpt-6.2-sol` | high |
| Acceptance check | Codex `gpt-6.2-sol` | high |
| Browser verification | Codex `gpt-6.3-astra` | medium |
| Planner, low or medium plan tier | Claude `opus` | high |
| Planners, high or xhigh plan tier | Claude `opus` and Codex `gpt-6.3-astra` | high |
| Plan critic | Claude `fable` | high |
| Builder, low | Claude `opus` | medium |
| Builder, medium | Claude `opus` | high |
| Builder, high | Codex `gpt-6.3-astra` | high |
| Builder, xhigh | Codex `gpt-6.3-astra` | xhigh |
| Simplification | Claude `opus` | high |
| Code reviewers | Claude `opus` and Codex `gpt-6.3-astra` | high |
| Security reviewers | Claude `opus` and Codex `gpt-6.3-astra` | high |
| QA after a Claude build | Codex `gpt-6.3-astra` | high |
| QA after a Codex build | Claude `opus` | high |

Keep the assigned model. Only if Fable's usage limit is reached, switch to Opus
when available, otherwise choose Astra or Sol according to the task.

Run one independent critic per plan revision requiring critique. Code and security
reviewers have separate assignments even when they use the same model. For QA use the
actual builder of the highest-complexity merged implementation task. If no builder
merged changes, use the highest-complexity assigned builder or, if none, the coordinator.

Classify each fix by task complexity and use the matching builder row.

## Review tiers and depth

Review depth uses two assessments of aggregate risk. Consider affected area, coupling, novelty,
failure impact, and observability.

Classify `plan_review_tier` after the understanding check. It controls the drafting mode.

Classify `run_complexity` from the reviewed plan. It controls code-review depth and QA. It may be
higher or lower than `plan_review_tier`.

Both are independent of per-task builder complexity.


| Tier | Typical risk | Round cap | Security review | QA |
|---|---|---|---|---|
| low | Isolated, well understood | 1 | No | Skip |
| medium | Meaningful interactions in one area | 2 | Round 1, then on trigger | Run |
| high | Broad coupling or high failure impact | 3 | Round 1, then on trigger | Run |
| xhigh | Systemic, novel or subtle invariants | 5 | Round 1, then on trigger | Run |

This table is the sole tier-to-policy mapping. Auth/authz, payments, destructive data migration,
security-critical logic, and concurrency or consistency primitives are never below `high`.

## Task complexity and builder routing

Classify by the judgement remaining after planning, the consequences of mistakes and
the difficulty of verification. Use low for routine work, medium for local choices,
high for substantial cross-boundary work and xhigh for unresolved, difficult reasoning.
Consider coupling, novelty and hidden failure modes. Choose the higher tier when
uncertainty materially affects correctness. Apply the same security minimums as above.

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

**Claude in `<WT>`** (planner, critic, reviewer, additional scout):

```bash
nclaude --model <opus|fable> --effort <effort> --permission-mode bypassPermissions
```

**Claude in a task or QA worktree** (builder, fix, QA):

```bash
nono run --profile my-claude --allow-cwd --allow-gpu \
  --read "<RUNDIR>" --allow "<OUTPUT_DIR>" -- \
  claude --model opus --effort <effort> --permission-mode bypassPermissions
```

**Codex in `<WT>`** (scout, plan fact check, planner, critic, reviewer, acceptance check, browser
verification):

```bash
ncodex --model <gpt-6-luna|gpt-6.3-astra|gpt-6.2-sol> -c 'model_reasoning_effort="<effort>"' \
  --sandbox danger-full-access --ask-for-approval never
```

**Codex in a task or QA worktree** (builder, fix, QA):

```bash
nono run --profile my-codex --allow-cwd --allow-gpu \
  --read "<RUNDIR>" --allow "<OUTPUT_DIR>" -- \
  codex --model gpt-6.3-astra -c 'model_reasoning_effort="<effort>"' \
  --sandbox danger-full-access --add-dir "<OUTPUT_DIR>" --ask-for-approval never
```


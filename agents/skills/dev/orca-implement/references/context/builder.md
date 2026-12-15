# Builder context

## Load when

Read this file in Phase 5 before registering build tasks or writing an agent task. Reuse it for
every build and fix task.

## Assignment inputs

Register the stable task ID, sequence, slug, kind, requested routing and dependency IDs
in the manifest. Record project commands and conventions once under `tooling`. When
ready, add the actual worktree ID, absolute path, starting commit and branch.

## Orca task spec

The Orca task spec contains only a stable pointer to the agent task:

```text
Run <RUN> task {seq}-{slug}. Read your full agent task first:
<RUNDIR>/tasks/{seq}-{slug}-agent-task.md (absolute path).
```

## Create the agent task

Write just the meaningful assignment content to a private Markdown file in `scratch/`.
Describe the outcome, scope, relevant code, verification requirements, dependencies and
contracts. Reference approved decisions by ID and give any revised internal contract
or dependency detail this task needs. Avoid copying the entire plan.

For fixes include the problem ID, reproduction and expected result, prior attempts and
what should change. For conflicts identify the branch to merge using a real merge commit.
For simplification include the apply-mode instructions and scope from Phase 5.

Use [the worker helper](../orca-mechanics.md#worker-helper) to generate the stable
packet from `references/templates/agent-task-template.md`. Inspect it before assignment.
Keep the pointer unchanged on follow-ups. Regenerate for replacements after reconciling
old workers, preserving previous attempts.

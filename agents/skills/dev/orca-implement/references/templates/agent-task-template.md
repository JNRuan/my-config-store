# Agent-task template

Write `<RUNDIR>/tasks/{seq}-{slug}-agent-task.md` in exactly this shape. The agent task is the
worker's complete instruction for one task. The worker rereads it on every dispatch.

Braces mark what the coordinator fills. Text outside braces stays as written.

```markdown
---
run: {RUN}
task: {seq}-{slug}
kind: {build | fix}
origin: {plan | simplify | verification | review r<ROUND> | qa | conflict}
created: {ISO 8601 UTC}
modified: {ISO 8601 UTC}
---

# Agent task: {seq}-{slug}

## Objective & scope

{What this task must deliver, in one paragraph. Then its edges: what it must not touch, and what
neighbouring tasks own.}

{For a fix task: each finding, failing check, or conflict this task resolves, with the failing
command, its output, and the reproduction.}

{For conflict resolution: the branch to merge, and the instruction to merge it with a real
`git merge` and a merge commit, never a rebase, cherry-pick, or reimplementation.}

## Plan excerpt

{This task's content from the approved plan, faithfully transcribed into Markdown: What, Why,
Dependencies and Inputs, Contracts, Constraints and Context, Relevant existing code, Verification
requirements, Covers. Preserve code, identifiers, and commands exactly. Include relevant `PD-n`
rationale, supplied-design constraints, asset paths, and the source anchor and approved revision.
Exclude HTML markup, other tasks, and coordinator-only orchestration instructions.}

{For a fix task: the plan material the fix touches, copied verbatim. The original task's section
when fixing that task's code. The acceptance criterion a verification failure traced to.}

The full plan is at `<PLAN_PATH>` and the approved brief at `<BRIEF_PATH>`, resolved from the
manifest's artefact paths. Read them and relevant design assets for context. Build only this task.
Escalate a required material change to features, approach, fixes, or pinned contracts before
implementing it. The coordinator must revise, critique, and obtain approval of the changed plan.

## Inputs from completed tasks

{For each dependency task, what it produced that this task uses, taken from its report after merge:
exported names, file paths, schema changes, decisions it made within its contracts. `None` when the
task has no dependencies.}

## Contracts

{The pinned interfaces this task obeys or produces, copied verbatim from the plan's Contracts
section: signatures, schemas, routes, types. Only the contracts this task's plan section names.}

Respect the approved contracts. If a required contract cannot work as pinned, stop and escalate.
For simplification, distinguish intentional constraints from internal implementation choices.
Leave optional changes requiring a decision unapplied. Report the location, benefit and reason
for deferral without pausing the run.

## Assumptions

- Validated: {each assumption scouting or a merged task confirmed, with its `path:line` evidence}
- Open, yours to verify: {each assumption the plan's Assumptions section names this task to verify.
  Confirm it against the code before building on it.}

## Verification requirements

{From this task's plan section, plus every Integration Verification boundary in the plan's
Orchestration section that this task touches.}

Invoke `{test-skill}` before you write or change a test.

1. Existing coverage to run (must still pass): {test files or commands}
2. Tests to add or update: {behaviours and scenarios, not test code}
3. Edge cases to cover: {behaviours}
4. Manual checks: {steps that need no browser, or `none`}

Check UI behaviour through tests and the project commands. The coordinator runs every browser check
after merge.

{For a fix task: replace the four items with each finding's exact reproduction, then the applicable
project checks.}

## Project tooling

{Every command copied verbatim from the plan's Project Tooling section.}

Setup hook:    {what the orca.yaml setup script did on worktree create, or `none`}
Install:       {command}
Build:         {command or `none`}
Test:          {command}
Lint:          {command or `none`}
Typecheck:     {command or `none`}
Format check:  {command or `none`}
Format write:  {command or `none`}
Dev server:    {command and port, or `none`}
Commit style:  {the repository's commit-message convention, from the plan}
Project rules: {each rule file from the plan's Project rules section, as path and one-sentence
summary, or `none`}

## Worktree & branch

Worktree (absolute): {task worktree path from the worktree-create response}
Branch: {task branch name captured from that worktree}

All work happens in this worktree. It is a fresh checkout. When Setup hook is `none` or does not
install dependencies, run the Install command before anything else. Anchor every shell command and
file operation to the absolute worktree path. A `cd` in one command does not move your session.

## Working with the coordinator

The coordinator wrote the brief and the plan, and manages this task. When you cannot resolve
something yourself from this agent task, the plan, the brief, and the code, ask the coordinator with
the preamble's `ask` command and wait for the answer. Ask rather than guess. Questions include, for
example, why the plan made a choice, how a contract behaves in a case the plan does not cover, how
your work meets a neighbouring task's, or which reading to take when the plan allows more than one.

If blocked, send an escalation instead of working around the blocker.

## Reporting

Commit the task's changes using the recorded commit style. When no edit is needed, explain why
and create no commit.

Write the full report to this absolute path:

<RUNDIR>/tasks/{seq}-{slug}-report.md

Include:

- task and dispatch IDs, actual HEAD, commit hashes and messages;
- files changed;
- checks run and their actual results;
- assumptions resolved and the supporting evidence;
- incomplete or concerning work.

Report actual outcomes. Redact sensitive details from output and evidence.

The report is the only file you may write outside the task worktree. Then report completion.

## Fix cycles

{Absent until the first verify-to-fix cycle.}

On re-dispatch, address the latest cycle first.

### Cycle {n}: {ISO 8601 UTC}

- Findings: {what failed verification or fell short of the requirements}
- Output: {the failing command and its output}
- Required change: {what must change before the next report}

### Retry briefing: {ISO 8601 UTC}

{Present only when a replacement worker takes over.}

- What each cycle attempted: {...}
- Each failure and its output: {...}
- Report path and relevant Git revisions: {...}
- Coordinator's diagnosis: {...}
- What the replacement must do differently: {...}
```

Append each verify-to-fix cycle under Fix cycles and update `modified`.

A fix task gets its own agent task. Its Fix cycles section holds only its own re-dispatch history.

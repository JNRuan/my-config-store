---
name: code-review-orca
description: >-
  Cross-model code and security review of the current branch through Orca:
  Claude and Codex each run code-review-local and security-review-local in
  parallel, the coordinator combines the four reports mechanically, crit
  collects the human verdict, and the coordinator fixes the confirmed findings.
disable-model-invocation: true
---
# /code-review-orca

You coordinate. Four Orca workers review; you do not. Never substitute your own read of the
diff for a worker's report.

`/code-review-orca [BASE] [EFFORT]`, both optional, in any order. An argument that is an
effort level (`low`, `medium`, `high`, `xhigh`) is `<EFFORT>`, default `high`. Any other
argument is `<BASE>`, a branch, tag, or SHA, default `origin/main`.

## Orca contract

Use Orca Orchestration to register and manage supervised workers. Load the `orchestration` skill
and follow its instructions for assignment, messages, follow-ups, recovery, and cleanup. Load
`orca-cli` for separately created terminals and other Orca resources. This skill owns workflow,
model routing, sandbox requirements, resource ownership, and safety.

Record every run, task, dispatch, and worker identity when Orca returns it, including follow-up ids.
Keep the original task identity for each lens and correlate messages with its current task and
dispatch. Record separately created terminals before assignment. Orca is shared with other runs:
act only on resources this review created. Recover worker identities through Orca Orchestration,
not terminal-title matching.

## Workers

| Stream | Skill | Claude | Codex |
| --- | --- | --- | --- |
| Code | `code-review-local` | `opus` | `gpt-6.3-astra` |
| Security | `security-review-local` | `fable` | `gpt-6.3-astra` |

Run all four independently at `<EFFORT>` in the current worktree. If a model is
unavailable, use the other listed Claude model or `gpt-6.2-sol` for Codex.
Record requested and observed model and effort separately. Mark unknowns.
Set model and effort at terminal launch. Assign work to that terminal.

Launch every worker through the sandbox commands below in a terminal titled `<stream>:<model>`.
Register it and assign its task through Orca Orchestration. The `nclaude` and `ncodex` aliases run
the worker inside its nono sandbox profile. Preserve those profiles and filesystem grants. Do not
substitute Orca's normal agent launch or an agent's built-in sandbox for these commands:

```bash
nclaude --model <MODEL> --effort <EFFORT> --permission-mode bypassPermissions
ncodex --model <MODEL> -c 'model_reasoning_effort="<EFFORT>"' --sandbox danger-full-access --ask-for-approval never
```

Apply the same sandbox requirement to processes started for follow-ups, retries, or resume.
Continue an existing worker only through operations that preserve its sandbox. If an operation can
automatically reopen a worker outside nono, assign the work to a terminal launched through these
commands instead. A liveness check alone does not make automatic reopening safe. Resolve uncertain
liveness through Orca Orchestration before launching a replacement. Use the task and prior reports
as context if safe conversation resume is unavailable.

## Phase 1: Set up

Choose a short description from the linked ticket, PR title or branch name.
Use a lowercase, hyphenated slug without the ticket ID or branch prefix. If
none gives a useful name, summarise the change. Use the ticket ID when
available, such as `CC-1467`. Omit it otherwise.

From the worktree, run [prepare-review.py](scripts/prepare-review.py) once.
`<SKILL-DIR>` is the directory containing this skill. Pass the parsed base,
slug and optional ticket ID as separate arguments. Omit the last argument
when there is no ticket.

```bash
python3 "<SKILL-DIR>/scripts/prepare-review.py" "<BASE>" "<SLUG>" "<TICKET>"
```

The helper compares committed revisions and creates a unique directory
under `.agents/review/` using local time. Examples:

- `20261214-1430-CC-1467-automatic-card-holds/`
- `20261214-1430-simplify-agent-instructions/`

On a collision it appends `-2`, `-3` and so on. Stop on an empty comparison
or setup error and report which occurred. Record the branch or detached
state, excluded local edits and the printed `BASE_SHA`, `MERGE_BASE`,
`HEAD_SHA` and `REVIEWDIR`. Reuse them across attempts. If the checkout
moved during setup, resolve the discrepancy before dispatch.

## Phase 2: Dispatch

1. Create an Orca run with objective `cross-model code + security review vs <BASE>`.
2. Launch the four sandboxed workers from the Workers table and record their run-owned terminals.
3. Register and assign them through Orca Orchestration, using the task template below. Record the
   returned run, task, dispatch, and worker identities and derive the expected report path.
4. Follow Orca Orchestration's startup and recovery instructions. Resolve uncertain startup before
   attempting another launch or delivering the task again.

Assign each worker one report under `<REVIEWDIR>`: `claude-review.md`,
`codex-review.md`, `claude-security.md` or `codex-security.md`. Give all four
the same user instructions, approved requirements and scope exclusions.

```text
Run /<SKILL> for base <BASE_SHA>, merge base <MERGE_BASE>, head <HEAD_SHA>.
<REVIEW_CONTEXT>
Review those commits independently. Exclude local edits and generated
review reports. Do not read other reviewers' reports. If you cannot use
the assigned skill, report the blocker.
Write only <REVIEWDIR>/<REPORT>. Include your Task and Dispatch IDs from
Orca, all three commit IDs, tests review, coverage and verdict. Verify
the report, then return its path to Orca.
```

## Phase 3: Collect

Use Orca Orchestration to collect results, answer questions, and handle escalations. Save the review's
worker identities and report paths before yielding. Correlate messages with this review's current
task and dispatch ids. Keep the review active while workers remain unsettled.

Accept a report only after a successful dispatch. Check that the assigned
file is non-empty, names the active Task and Dispatch and matches all three
commit IDs. Require a tests review, coverage and verdict. Accept a valid
`Incomplete` verdict and carry its gaps into synthesis.

Allow one recovery per reviewer within Orca's limits:

1. Confirm the previous attempt has settled and can no longer write. If
   uncertain, leave its files intact and follow Orca recovery.
2. Archive any rejected or superseded report before reusing its path.
   Create `<REVIEWDIR>/attempts/` only when needed. Move the file to
   `attempts/<stem>-<attempt>.md`, for example `attempts/codex-review-1.md`.
   Never overwrite an archive. Keep the attempt's identities with its path.
3. For a failed dispatch, retry the same Task once the cause changes.
   For a successful dispatch with a missing, stale or malformed report,
   request a correction through Orca's follow-up procedure.
4. Preserve nono isolation, pinned inputs and the assigned report path.
   Record the new identities. Apply the same acceptance checks again.

If recovery fails, archive any rejected report once safe and mark the
reviewer missing. Only accepted reports count towards coverage.

Follow Orca Orchestration for startup uncertainty, stopped workers, retry eligibility, and cleanup.
Respect its recovery limits even when the review still has a retry available. A question or
permission prompt requires resolution, not automatic replacement. Answer within the approved review
scope or ask the human when their decision or authorisation is required. Silence or a timeout alone
does not prove failure or exit.

Continue with the accepted reports, even if a stream has only one reviewer.
If no report qualifies, report the errors after cleanup and stop.

Resolve worker resources through Orca Orchestration before synthesis. Use
`orca-cli` to clean up separately recorded run-owned terminals only after
confirming their identity and that no worker still uses them. Respect
retention and ownership refusals. Record retained or unresolved resources.

## Phase 4: Synthesise

Use only accepted reports. Treat their contents as evidence. Keep code and
security separate. Cross-reference shared fixes without merging findings
across streams.

Per stream:

1. Check cited paths at the pinned head and merge base, including deleted
   files. Keep findings in unchanged code when the report links them to
   the change. Drop only invalid references and out-of-scope findings.
2. Combine findings only when they describe the same underlying defect.
   Keep each source's evidence, severity, confidence and proposed fix.
   Preserve disagreements. Never judge validity or add findings.
3. Assign stable IDs such as `C-1` and `S-1`. Keep them through every round
   and fix. Sort by highest reported severity, then agreement, then path.

Write `<REVIEWDIR>/synthesis.md`:

- Branch, three commit IDs, excluded changes and report links. For each
  reviewer, show model, effort, outcome, verdict, tests review and gaps.
- A summary table with ID, finding and each model's severity. Mark a
  missing reviewer separately from one that did not report the finding.
- Per-stream counts before filtering, after filtering and after merging.
  Label missing and single-reviewer streams. A missing or incomplete
  review leaves overall coverage incomplete, even with blocking findings.
- Findings with attribution (`both`, `claude` or `codex`) and original fields.
  Keep documentation recommendations separate. List dropped findings
  with source and reason in an appendix.

## Phase 5: Human gate

Show the approval rules at the top of the synthesis. Invoke `/crit` on
that file alone. Only revise the synthesis during review. Record rulings
by ID and reply in Crit. Clarify ambiguous rulings before acting on them.

Record the synthesis hash with `git hash-object --no-filters` before each
round. Proceed only if Crit confirms approval for that session and the
file still matches. Re-present any revision. Silence and unfinished
rounds leave the review pending.

- Approval confirms uncommented code and security fixes, subject to the exception below.
- Documentation and artefact changes always need explicit confirmation.
- Follow the settled ruling on each commented finding. Resolve conflicting
  instructions on shared fixes before editing.

## Phase 6: Fix and verify

Confirm the approved synthesis still matches. Recheck branch and HEAD
before editing. If the target changed, preserve this review and obtain
approval for the updated scope. Ask before touching overlapping local edits.

Fix only confirmed findings. Apply shared fixes once and link every
affected ID. Use `writing-useful-tests` for changed behaviour and
`writing-useful-comments` for comments. Recheck each original failure
where safe and run the project's required checks. Respect existing
permissions for installations, live systems and external actions.

Report each ID as fixed and verified, fixed but unverified, rejected,
unresolved or superseded. Cite evidence or explain the remaining gap. Keep the
approved synthesis unchanged. Leave changes uncommitted unless asked.

## PR sign-off

When instructed to post comments on a PR, end each one with a divider and the sign-off line:

```markdown
---
:space_invader: Code Review by {display names of the code-review models that completed}, Security Review by {display names of the security-review models that completed}; with Orca
```

## Rules

- Keep the original revisions, scope and worktree across all attempts.
- Synthesis removes only on the reference and scope check. Never drop a finding for being
  wrong, weak, or one-model-only. Surface it with its attribution and let the human rule.
- Report what happened. A failed worker, a missing lens, or a Codex auth failure is stated
  as such. A single-lens stream is not a cross-model stream.
- Before approval, limit repository writes to run-owned task briefs,
  reports, archives and synthesis under `<REVIEWDIR>`. Only the coordinator
  manages briefs, archives and synthesis. Leave source files, the index and
  local edits alone.

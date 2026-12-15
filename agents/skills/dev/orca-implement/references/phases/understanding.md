## Phase 1: Scout

Run these read-only lenses in parallel:

- **Discovery**: find project mechanics, tooling commands, `.env` presence, the commit-message
  convention and relevant code locations. Use the coordinator's setup assessment.
  Find the project rules that touch this task, such as `CLAUDE.md`,
  `AGENTS.md`, `CONTRIBUTING.md`, `CONTEXT.md`/`GLOSSARY.md`, `DESIGN.md`, `ARCHITECTURE.md`,
  `STYLEGUIDE.md`, or `CONSTITUTION.md`, at any depth. Report their paths, not their contents.
- **Comprehension**: establish current behaviour, affected code, and dependencies on existing code.
- **Test coverage**: find existing coverage that needs adjustment and important gaps to close.
- **Additional lenses**: add a lens when the task needs evidence not covered above.

Read `references/context/scout.md` and resolve a self-contained `<TASK_CONTEXT>` for each lens.
Dispatch one scout per lens in `<WT>` as task `scout-<SLUG>`, confirm delivery and collect.
Use shared worker recovery on failure.

After collection:

1. Record each missing scout role under Incidents in `summary.md`.
2. Cover what that role should have found yourself, reading the code and running read-only commands,
   until the reports and your own evidence cover project mechanics, current behaviour, and tests.

Read every completed report. Carry confirmed findings into the brief and the planner brief. Record
each unresolved assumption that has a sane default in the brief's Assumptions section, unless the
assumption is a human-owned decision. Put every other one in the Questions section.

## Phase 2: Understanding check

The understanding check settles the task contract before planning. It reconciles the task source,
repository evidence, and human intent. Before autonomous work begins, it puts every decision the
coordinator must not make alone to the human.

Write `<BRIEF_PATH>` using the content guidance in `references/templates/brief-template.md`.
Preserve stable anchors and supplied design provenance while choosing an appropriate HTML layout.

Include the intended source and target branches, any inherited work, available resources
and missing permissions. Group decisions the human owns in the first version. Before opening
the brief, and before reopening each
revised version, check it and fix what fails:

- every `R-n` states a behaviour a criterion can test, with no implementation detail;
- every `R-n` has at least one `AC-n`, and every `AC-n` states observable behaviour and how it will
  be verified;
- Scope lists both In and Out;
- every `C-n` is verifiable;
- Questions are in impact order;
- every `Q-n` is a full question with one to three suggested answers and a marked recommendation;
- every `A-n` gives its default and reasoning, and none is a human-owned decision;
- every repository claim cites `path:line`.

Use [capture and record](../run-state.md#artefacts-and-approvals) for this gate.
Open `<BRIEF_PATH>` with the mapped `{human-review-skill}` and run its documented review loop.
For HTML, use its local-page review mode. The mapped skill owns review commands and receipts.

Apply every answer and comment to the brief. Fold each answer into the section it settles. Retain
its question ID, source, and resolution at a stable anchor and remove it from open questions.
If an answer reveals more questions, group all of them into the next version. Reopen
the brief and run the printed next-round command.

Continue until every question is answered and the human completes a round with no comments.
Check the reviewed snapshot and record approval of that exact document and its referenced
assets as `references/run-state.md`
defines. Set `run_page.title`, `run_page.goal`, and `run_page.constraints` from the approved brief.
Treat the approved brief and every human answer as settled facts during planning. Do not carry
a known question into
the plan as an open assumption.

If the mapped review skill is unavailable, run the same loop in the conversation and require
explicit approval. An explicit rejection or cancellation runs the abort routine with status
`blocked`. Update the manifest before Phase 3.

# Acceptance-check context

## Load when

Read this file in Phase 6 after the project checks have run and before creating an acceptance-check
task. Reuse it for every later pass.

## Required values

Resolve:

- `<RUNDIR>`;
- `<BRIEF_PATH>` and `<PLAN_PATH>` from manifest `artifacts` paths;
- `<START_SHA>`, the inherited implementation before this run changed it;
- `<PASS>`: the number of acceptance checks run so far in this run, plus one;
- `<CRITERIA>`: all approved criterion and constraint ids;
- `<PREVIOUS_PASS_HEAD>`: the `start_head` of the previous acceptance-check dispatch record, unused
  in pass 1;
- `<PREVIOUS_REPORT>`: the previous pass's report path, unused in pass 1;
- `<PREVIOUS_CONTEXT>`: empty in pass 1. After pass 1:

  ```text
  Compare <PREVIOUS_REPORT> with `git diff <PREVIOUS_PASS_HEAD>..HEAD`. Decide which
  conclusions might have changed, including through shared dependencies, permissions,
  contracts and configuration. Recheck affected or uncertain conclusions and revisit
  earlier gaps when circumstances change. Carry forward unaffected verdicts with their
  original evidence, reasons and checked revisions.
  ```

- `<SWEEP>`: empty after pass 1. In pass 1:

  ```text
  Identify material changes introduced by this run outside the approved scope in
  `git diff <START_SHA>..HEAD`, including simplification and excluding run artefacts.
  Allow implementation choices that reasonably support the approved intent. Cite the
  change and relevant constraint. Report conflicts with inherited work separately.
  Preserve existing work unless the approved task explicitly requires changing it.
  ```

The task is `acceptance-check-<PASS>` and the report is
`<RUNDIR>/scratch/acceptance-check-<PASS>.md`.

Supply the complete criteria on every pass. In pass 1 cover every item. On later passes
let the worker select rechecks. If previous evidence is missing, verify the affected items afresh.

## Dispatch template

```text
Read the approved brief at <BRIEF_PATH> and the plan at <PLAN_PATH>. Assess the full set of
criteria and constraints against the integrated HEAD in this worktree: <CRITERIA>.
<PREVIOUS_CONTEXT>

For each item requiring verification, inspect the code, run relevant project commands and
covering tests, and exercise the behaviour where possible. Leave implementation files unchanged.

Report each criterion and constraint by id as one of:

- verified, with the command output or path:line evidence and the checked code revision;
- not met, with what is missing;
- not verifiable here, with the reason.

Record the actual HEAD and any dirty implementation state. Preserve the previous report's code
revision for unchanged evidence. Distinguish static inspection from executed checks and planned
behaviour. Assess scope only for the requested sweep. Leave design and code quality to review.

<SWEEP>

Write the full report to <RUNDIR>/scratch/acceptance-check-<PASS>.md. That report is the only file
you may write. Then report completion.
```

# Browser-verification context

## Load when

Read this file in Phase 7 round 1 when `browser_verification.policy` is `run`.
Use it after fixes that can affect browser behaviour, including through backend changes.
Scope the rerun to affected or uncertain pages and interactions.

## Required values

Resolve:

- `{browser-skill}` from `references/skill-map.md`;
- `<WT-PATH>`;
- `<DEV_SERVER_URL_OR_COMMAND>` and `<PORT>` from the plan's Project Tooling;
- `<AFFECTED_PAGES>`;
- `<INTERACTIONS>`;
- `<EXPECTED_RESULTS>`;
- `<RUNDIR>`;
- `<PASS>`: the number of browser verifications run so far in this run, plus one.

On the first pass include every applicable browser check from the plan in `<INTERACTIONS>`
and `<EXPECTED_RESULTS>`. On later passes cover affected or uncertain behaviour.

The task is `browser-verification-<PASS>` and the report is
`<RUNDIR>/scratch/browser-verification-<PASS>.md`.

## Dispatch template

```text
Verify the integrated UI from <WT-PATH> using /{browser-skill}. Follow the supplied
Browser testing instructions for a visible Orca pane.

Before starting a dev server or running tests, identify any live services they can affect. Use
disposable test data. Live-data changes, external messages, and paid calls require user
authorisation. Existing authorisation is enough.

Dev server: <DEV_SERVER_URL_OR_COMMAND>
Port: <PORT>
Affected pages: <AFFECTED_PAGES>
Interactions: <INTERACTIONS>
Expected results: <EXPECTED_RESULTS>

Save screenshots to <RUNDIR>/screenshots/ as {description}_{sequence}.png. Capture screenshots for
passing and failing checks. Undo any interaction that changes real data. Stop every dev server you
start. Report the checks performed, actual results, screenshot paths, actual code HEAD and any dirty
implementation state, and any unverified behaviour. Distinguish observed screenshots from supplied
designs or mockups.

If the dev server does not start, try at most three times: another port, confirm that .env exists,
run an authorised install command if dependencies are missing. After the third failure, report
`not verified: dev server unavailable` with every startup error.

Write the full report to <RUNDIR>/scratch/browser-verification-<PASS>.md. That report and the
screenshots are the only files you may write. Then report completion.
```

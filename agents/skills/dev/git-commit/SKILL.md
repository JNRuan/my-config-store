---
name: git-commit
description: >-
  Draft or revise commit messages in the repository's style. When asked
  to commit, group related changes, preserve partial staging and verify
  the resulting commits.
---

# Git commit

For a wording request, review the selected diff and return the message
without staging or committing. Create commits only when authorised.
Honour existing authorisation. Pushing and rewriting history each need
their own authorisation.

## Select the work

Check the repository, branch, HEAD and `git status --short`. Inspect
`git diff --cached`, `git diff` and relevant untracked files separately.
Record which unrelated changes are staged, including partial files.

Follow the caller's explicit selection first. Otherwise use the work
established by the current task, or the index for a request about staged
changes. An empty index alone is no reason to ask. Ask when plausible
selections differ materially or edits overlap and ownership is unclear.

## Choose the commits

Default to a single commit for the requested work. Keep related implementation,
refactoring, tests and documentation together, even across components or layers.

Split only when the work contains genuinely independent changes that someone
would reasonably want to review or revert separately. When in doubt, keep
them together.

Respect the caller's grouping and any workflow checkpoints. Avoid separate
commits for intermediate attempts or formatting that belongs with the change.

## Style detection

Use the user's requested style first, then the repository's declared rules
in its contribution guide or commit tooling. Otherwise sample recent subjects
with `git log -30 --no-merges --pretty=%s`. On an unborn branch, skip the log.

Read the reference for the selected style. When inferring it, use the clear
majority in the sample.

- [Conventional](references/conventional.md) for type prefixes such as
  `feat:`, `fix(api):` or `refactor!:`.
- [Scoped](references/scoped.md) for other area prefixes such as `billing:`.
  Use this fallback for mixed or empty history.
- [Plain](references/plain.md) for subjects without prefixes.

## Shared message rules

Write for a developer who knows the codebase and never saw the session.
Use the project's names. Leave out agent tasks, phases and iterations.

- Write an imperative subject of at most 72 characters, without a trailing
  full stop. Follow the selected style for capitalisation and prefixes.
  The description should complete “This commit will …”.
- Say what changes for the user or caller. Prefer `stop the list rewriting
  its URL on every render` to `add a ref guard to the URL effect`.
- Default to a subject alone. Add a short body when the cause, constraint
  or trade-off would be hard to recover from the diff. Explain the reason
  and the change. Wrap prose at about 72 columns.
- Mark breaking changes and format trailers according to the reference.
  Use only established ticket IDs, authors and required attribution.

## Editorial review

Read the full diff for each proposed commit. Give one independent subagent
the messages together, each paired with its own diff, plus the relevant
style rules. Omit the implementation conversation. Keep the editor read-only.

Ask the editor to explain what each commit does from the message alone,
then compare that reading with the diff. Flag unclear wording, missing
changes and unsupported claims. Return tighter wording where it helps.
Use `writing-standards` when available.

Check revisions against the selected changes yourself. If delegation is
unavailable, do the same pass directly. Preserve exact caller-supplied
messages and fixed checkpoint formats without an editorial round.

## Create and verify each commit

1. Choose how to isolate the patch before staging. Preserve existing
   staging decisions and add only selected hunks. With unrelated changes
   staged, reserve `--only` for whole files. Git takes named paths from
   the working tree, including unstaged edits. If you cannot isolate
   the selection safely, explain the overlap and ask before proceeding.
2. Immediately before committing, check HEAD and the exact proposed patch.
   For an index commit, inspect `git diff --cached`. For whole paths,
   inspect `git diff HEAD -- <paths>` after staging any new files.
   Resolve unexpected differences before proceeding. Skip empty groups.
   If nothing qualifies, report that and stop.
3. Pass the message as literal data. For an index containing exactly the
   selected changes, use a quoted heredoc.

   ```bash
   git commit -F - <<'COMMIT_MESSAGE'
   <reviewed message including any body and trailers>
   COMMIT_MESSAGE
   ```

   For the whole-file case with other paths staged, use
   `git commit -F - --only -- <paths>` with the same literal input.

4. If a hook or signing step fails, inspect the error and any changes it
   made. Recheck HEAD and staging before retrying. Keep checks and signing
   enabled. Never amend an earlier commit as automatic recovery.
5. Inspect `git show -1 --format=fuller --patch HEAD` and the remaining
   status and diffs. Confirm the new commit has the intended parent,
   message and changes, and unrelated hunks retain their staging state.
   Stop before further commits or a push if anything differs unexpectedly.

Report each commit's short SHA and subject, plus any work left out.

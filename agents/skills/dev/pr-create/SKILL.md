---
name: pr-create
description: >-
  Draft a PR description in chat, or use `gh` to create or update a
  pull request on GitHub. Use for PR summaries, draft PRs and publication.
---

# PR Create

Use [Summary-only mode](#summary-only-mode) for wording requests such as
“draft a PR description”. Use [Creating the PR](#creating-the-pr) for
requests to create, open or update a PR, including “open a draft PR”.
Honour existing publication authorisation. If intent is unclear, return
the wording in chat.

Use `writing-standards` for prose when available. Follow this skill's rules
for PR structure and content. If a writing skill is missing, continue
with the guidance below.

## Establish the target

Check the repository root, branch, HEAD and remotes in the worktree that
will run Git. Use that root throughout. Identify the target GitHub repository
and the source repository and branch, including any fork. Never print
credentials from remote URLs.

### Find the PR before drafting

For a named PR, use `gh pr view` with the number or URL and the fields
below plus `state`. Confirm the PR is open before editing. Otherwise
query the target repository for open PRs from the source branch.

```bash
gh pr list --repo "$repo" --state open --head "$branch" \
  --json number,url,baseRefName,headRepositoryOwner,headRepository,headRefName,headRefOid,isDraft,title,body
```

Match the head owner and repository as well as the branch. Honour an
explicit base. Use the matching PR number throughout. Resolve ambiguity
before publication. A failed lookup does not establish that no PR exists.
Keep the error visible. Create only after a successful lookup finds no
match and the caller authorised creation. An update request alone cannot
open a replacement PR.

Read the existing title and body before writing. Retain relevant decisions,
issue links, human notes, checklists, validation results and accurate images.
For an edit limited to PR wording, use the published head. Do not push
local commits with a description edit.

If GitHub access fails, stop publication. Return a local draft when
the comparison is available and explain what could not be verified.

### Read the committed change

1. Use the requested base, then the existing PR's base, then the target
   repository's default branch. Resolve the base and intended head to
   commit IDs. Use the published tip for PR wording edits and the local
   tip for branch drafts or publication. Never target the source branch
   as its own base in the same repository.
2. Read `git log <base>..<head> --oneline` and `git diff <base>...<head>`.
   For large changes, start with the stat and read the patch in groups.
   Read surrounding code at the reviewed revision. Exclude local edits
   identified by `git status --short`.
3. If the revisions cannot be resolved or the comparison is empty, say
   so and stop. Never substitute unrelated working-tree changes.

## Write for the reviewer

Before drafting, read [Which changes get figures](references/diagrams.md#which-changes-get-figures)
and decide whether diagrams would help. If they would, follow the reference
to choose, draw and verify each figure.

Follow the applicable PR template from the repository root, `.github/`
or `docs/`, including their `PULL_REQUEST_TEMPLATE/` directories. Honour
caller requirements such as outstanding issues at the top of a draft PR.

Keep the title separate. Use an imperative description of the whole change,
usually under 70 characters. Follow repository title conventions, including
type prefixes where used. Check recent merged PR titles if unclear.

Use the project's domain terms. Explain what the change delivers and why
it matters to someone who did not follow the work. Leave out agent logs
and planning artefacts unless they are themselves the change.

### Test plan

Include only meaningful checks outside automatic CI. For each manual,
browser or integration check, describe the action and expected outcome.
Tick it only when evidence confirms the result for the reviewed changes.
Omit the section when no additional verification is warranted. If the
template requires it, say that no additional checks are needed.

Keep automatic CI checks out of the checklist. Mention known failures or
skipped checks under risks or known issues when they affect the review.
Do not rerun checks or wait for CI just to write a PR.

### Default structure

When there is no template, use the sections that help a reviewer. Omit
empty or repetitive sections.

- **Summary.** Lead with the user outcome or problem solved. Flag breaking
  changes here. Put any [figures and code map](#visuals) immediately after
  the opening paragraph, before Risk and Changes.
- **Risk.** Lead with the most disruptive change. Explain who is affected,
  deployment order and what makes rollback difficult when relevant.
- **Changes.** Group related behaviour. Explain important decisions,
  deliberate exclusions and known issues left unfixed, with reasons.
- **Evidence.** Use available examples, before-and-after images or brief
  results that demonstrate the change. Redact sensitive details.
- **Test plan.** Include the [additional checks](#test-plan) when relevant.

## Visuals

A [code map](references/diagrams.md#the-step-table) can stand alone.
Prefer the optional `archify` skill for rendered figures.

When diagrams help, use this order under Summary. Follow the repository's
template if it specifies another location.

1. **Feature explanation.** Show what changes for the user or caller.
   Place any supporting decision table immediately after the caption.
2. **Code walkthrough.** Follow the caption with the matching step table.
   For infrastructure-only changes, show the resources and boundaries instead.
3. **Optional third figure.** Include it only when it answers a question
   the first two leave open.

Use at most three diagrams per PR. Start each figure with
`### Figure N. <what the change does>`, followed by the diagram and a
one-line caption. Use the heading as the image's alt text.

## Sign-off

Use the caller's or repository's sign-off when supplied. Otherwise end
with one horizontal rule and `:space_invader: Built with <harness> + <models>`.
Use verified display names for models that contributed to the implementation.
List each once and omit effort levels. Omit unknown components and use
`:space_invader: PR created by Agent` if attribution is unknown.

Keep accurate attribution when editing an existing PR. A wording edit
does not make the editor an implementation author.

## Editorial review

Give one independent editorial subagent the final title, body, template,
verified facts and required disclosures. Include any figures and code map
in the same pass. Omit the implementation conversation.
Ask whether a new reader can understand the purpose, changes, risks and
validation. Have the editor return revised wording and flag unsupported
claims. Preserve links, required sections and attribution. The editor
must not change files or publish.

If delegation is unavailable, do the pass yourself. Check the final wording
against the diff and evidence. Redact secrets and personal data from prose,
output and images. Omit evidence that cannot be safely redacted.

## Summary-only mode

Return the title and paste-ready Markdown body in chat by default.
Keep local image paths outside the body. List any images to attach
separately. Never push, publish, edit a PR or upload attachments in this mode.

Write a file or replace the clipboard only when the caller requests it.
For a clipboard request, copy the Markdown body and give the title separately.
If the requested delivery method is unavailable, explain why and return the
draft in chat.

## Creating the PR

### Confirm the remote head

For wording-only edits, use the PR's recorded head and skip the push.

Before publishing a local branch, confirm that the branch and HEAD still
match the reviewed work. Compare the intended commit with the remote
branch using `git ls-remote --heads <source-remote> refs/heads/<branch>`.
An upstream alone does not establish that the latest commit was pushed.

If the branch is missing or behind, use a normal push to publish the
reviewed commit within the caller's authorisation. Verify the remote SHA
afterwards. Stop on lookup failure, divergence or a remaining mismatch.
Never force-push or switch targets to make a PR succeed.

### Publish and verify

1. Write the reviewed body to a unique private temporary file such as
   `pr-body-<branch-slug>-<unique-id>.md`. Pass the title as a literal
   argument. For each new or changed image, reference its local path in
   the temporary body and supply the same path with `--attach`. Keep
   unchanged attachment URLs. If the command lacks attachment support,
   replace new local references with text before publishing.
2. Use the verified target and source. For a fork, qualify the head branch
   with its owner where supported. Add `--draft` for a requested draft PR.

   ```bash
   gh pr create --repo "$repo" --base "$base" --head "$head" --title "$title" --body-file "$body_file"
   ```

   For an existing PR, edit by number. Pass only the requested fields.
   Preserve the base and draft status unless explicitly asked to change them.

   ```bash
   gh pr edit "$number" --repo "$repo" --title "$title" --body-file "$body_file"
   ```

3. Read back the created or updated PR by URL or number with `gh pr view`.
   Request the same JSON fields as the initial lookup plus `state`.
   Confirm the target repository, open state, base, source repository,
   branch, head SHA, draft status, title and body. Allow GitHub's attachment
   URL substitutions. Check that uploaded images have remote URLs and no
   local paths remain.
4. Return the PR URL and any discrepancies. If publication is uncertain,
   look up the PR before retrying to avoid duplicate PRs or uploads.

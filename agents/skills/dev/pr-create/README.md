# `pr-create`

`pr-create` writes a pull request description from the committed changes on
your branch. It can return a draft in chat, open a PR on GitHub or update
an existing PR.

## Examples

| Ask | Result |
| --- | --- |
| “Draft a PR description for this branch.” | A title and paste-ready Markdown in chat. No files, clipboard changes or uploads. |
| “Write the PR description and copy it.” | The title in chat and the body on your clipboard. |
| “Open a draft PR against main.” | A published GitHub PR marked as a draft. |
| “Update the PR description and show how retries work.” | An updated description that keeps relevant existing context and explains the retry flow. |

## What it does

The skill checks the repository and base branch, reads the commits and diff,
and follows the repository's PR template when one exists. It explains the
purpose of the change, material risks, known gaps and how to verify the result.
Uncommitted work stays out of the description. A wording-only update uses
the published commit and leaves local commits alone.

The test plan covers only checks outside automatic CI. Each item describes
an action and the expected result. If CI covers everything, the skill omits
the section unless the repository template requires it. Material CI failures
or skipped checks appear under risks or known issues.

An editorial pass checks whether someone unfamiliar with the work can
understand the PR. The agent checks the wording against the code and
evidence and redacts sensitive material before publication. A workflow
such as Orca can supply its own sign-off. Otherwise the skill credits the
known implementation contributors and preserves existing attribution.

When you publish a branch, the agent checks that the remote points to the
commit it reviewed. After creating or editing the PR, it checks the branch,
commit, draft status, title, description and attachments on GitHub. It
returns the PR URL and flags discrepancies without waiting for CI.

## Dependencies

| Tool or skill | When it's needed |
| --- | --- |
| [Git](https://git-scm.com/) | Required to inspect the branch and compare it with the base. |
| [GitHub CLI](https://cli.github.com/) (`gh`) | Required for publication. Authenticate with access to the target repository. Without it, the skill can still draft from local Git history. |
| [Archify](https://github.com/tt-a1i/archify) (`archify`) | Optional skill for custom diagrams. Install it separately if you want rendered figures. Its local workflow uses Node.js and Chrome or Chromium for browser validation. |
| [`writing-standards`](../../standards/writing-standards/README.md) | Optional editorial guidance. Its README lists the supporting writing skills, including `technical-writing` and `unslop`. |
| Subagent support | Optional independent editorial review. Otherwise the writing agent reviews the draft itself. |
| A clipboard tool | Only needed when you ask to copy the body. |

## Diagrams and code maps

For a change that spans several files, a short code map points reviewers to
the most important lines first. It works independently of any diagram.

When diagrams help, the agent places them immediately after the opening
summary, before risks and changes. The repository template takes precedence.

1. A feature explanation shows the outcome in plain language, with a
   decision table if needed.
2. A code walkthrough shows the flow, call sequence or change in structure.
   Its step table links the diagram to the code. For infrastructure-only
   changes, the second figure shows resources and boundaries.
3. An optional third diagram answers a question the first two leave open.

The three-diagram limit includes existing diagrams and Mermaid blocks.
Code maps, tables and product screenshots are separate.

For a more complex flow, the agent can use Archify to draw and validate
an SVG diagram in a local HTML viewer. It exports and inspects a static
PNG for the PR. The diagram source and viewer stay out of the repository.
Updating the wording alone reuses the existing image.

Image uploads require `--attach` support in [`gh pr create`](https://cli.github.com/manual/gh_pr_create)
or [`gh pr edit`](https://cli.github.com/manual/gh_pr_edit). If the agent
cannot produce, check or attach an image, it can explain the change with
a table, Mermaid or prose. It won't install tools or delay publication for
an optional diagram. Neither Playwright MCP nor `agent-browser` is required.

See [Diagrams and code maps](references/diagrams.md) for examples and
selection criteria, and [SKILL.md](SKILL.md) for the full workflow.

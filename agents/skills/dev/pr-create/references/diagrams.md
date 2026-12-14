# Diagrams in a pull request description

A reviewer who did not follow the work has to assemble the change from prose and a file list. A figure shows what the
change does: the feature, its rule and its steps. Each diagram in a description is a numbered figure.

## What counts as the change

The decision and every figure come from the hand-written edits that alter what the code does. Use the base and head
commits resolved by `pr-create`. List the changed files with `git diff --name-only <base>...<head>`.
Leave these files and edits out of the decision.

- Plans, tests, seed data and generated clients.
- Lockfiles and state files written by tools.
- Documentation, comments and agent instructions.
- Mechanical ripples, such as callers updated for a new argument or a new name.
- Files that only the formatter rewrote.

Check the patch to identify formatter-only changes. `git diff -w` can hide a meaningful change in indentation and
still show a re-wrapped line.

In a file with both kinds of edit, only the edits that alter behaviour count. The words "new" and "changed" always mean
behaviour, and so does a colour that marks them.

## Which changes get figures

Decide by judgement whether the change gets figures. They go in when they explain the change faster or more surely than
the prose does. No figure is a valid answer.

Changes that usually need none:

- a small change that a sentence or two describes in full, such as a one-line fix or the removal of a code path;
- a change to wording, copy or images;
- configuration and access grants;
- logging and metrics alone;
- a dependency upgrade, a rename, or a refactor that moves no responsibility, such as an extracted helper or a signature
  changed at every call site.

A change that gets figures gets them in this order:

1. **The feature explanation.** It shows what the system now does and what that changes for the people who use it. It
   uses plain words and leaves out code names, files and layers. It can use example data to show a case, and a markdown
   decision table can follow it when a rule needs its combinations spelled out.
2. **The code walkthrough.** It shows the path the change takes through the code. Each step carries its code name and a
   few plain words that say what it does. The lane or column a step sits in names the part that runs it and the file to
   open. It leaves out the business framing. Its step table follows it.
3. **A third figure, when it helps.** It adds what the first two leave out. Name the question it answers for a reviewer
   who did not follow the work. If you cannot name one, leave it out.

A description carries at most these three. Count existing diagrams and Mermaid blocks alongside new diagrams.
Code maps, decision tables and product screenshots do not count towards the limit.

These examples illustrate where figures often help. Use judgement for changes beyond this list.
No example automatically requires a figure.

| Signal in the change                                                                                                               | Why figures often help                                                                    |
| ---------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| 1. It changes the behaviour of an algorithm, business rule, user journey, workflow, state machine, event handler, background task, data pipeline or interaction between systems | A figure shows decisions, execution paths, relationships and outcomes that are hard to reconstruct from a diff |
| 2. It changes both sides of an interface, such as a client and a server                                                            | The reviewer can see how a change on one side affects the other                          |
| 3. It builds one feature across five or more files that play different parts in it, anywhere in the repository                     | A file list has no reading order                                                          |
| 4. It adds or alters a status, or what moves something from one status to another                                                  | A status is read in many places, and a diff shows them one at a time                      |
| 5. It changes a rule that has two or more inputs                                                                                   | Prose skips the combinations nobody thought about                                         |
| 6. Its effect depends on time or on a later event, such as a schedule, a snooze, a deploy or a backfill                            | When something happens is the part readers most often get wrong                           |
| 7. It fixes a bug or changes a calculation, and has a case that shows it                                                           | A reader checks one case faster than a rule                                               |
| 8. It changes what a person sees, and has logic the screen cannot show, such as a reconnect sequence or state kept across sessions | A screen shows one moment. It cannot show what happens between moments or across sessions |
| 9. It changes what connects to what in the infrastructure, or moves a boundary in the code                                         | A diff shows what was added and removed, not what is wired to what                        |

## The figure kinds

Each kind answers one question. Draw a kind only when the change raises its question.

### Kinds for the feature explanation

| Kind                    | Question it answers                                               | Useful when                                                                                                                                                                                                                                                                                      |
| ----------------------- | ----------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Behaviour flow          | What does the system now do, and what does that change for users? | The change adds or alters a rule, a trigger or an outcome                                                                                                                                                                                                                                        |
| Sequence in plain words | Who does what, and in what order?                                 | The feature plays out between people and the system over several steps or events                                                                                                                                                                                                                 |
| State diagram           | What states can it be in, and what moves it from one to the next? | The change adds or alters a status or a transition in something with a lifecycle, such as an invoice, an appointment or a checklist item. It helps most for a state that cannot be left, a transition that is now refused, or events that can arrive in any order and must end in the same state |
| Timeline                | When does it change?                                              | The effect depends on time or on a later event, such as a schedule, a snooze, a deploy or a backfill                                                                                                                                                                                             |
| Worked example          | What does the rule do to one case?                                | A bug fix, a data rule or a calculation has a representative case                                                                                                                                                                                                                                |

### Kinds for the code walkthrough

| Kind                        | Question it answers                                              | Useful when                                                                                                                                                  |
| --------------------------- | ---------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Code-flow map               | Where does each step run, and which file do I open to review it? | The path runs one way through several layers, each drawn as a lane. Also when the change has more than one entry point or readers of a new state             |
| Sequence in code names      | In what order do the parts call each other?                      | The order between parts is what matters: a round trip through a job, a queue or a webhook, a part visited more than once, or behaviour across several events |
| Structure, before and after | What moved?                                                      | A boundary moves and behaviour does not: a module split, or a responsibility moved between layers                                                            |

### Kinds for an infrastructure change

An infrastructure figure uses resource names. When the change is infrastructure alone, it takes the place of the code
walkthrough.

| Kind                             | Question it answers                             | Useful when                                                                                                                |
| -------------------------------- | ----------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| Infrastructure, before and after | What connects to what now, and what did before? | The change adds, removes or rewires resources, such as a queue or a bucket on a data path, or a service behind a new proxy |
| Boundary map                     | What sits on which side of a boundary?          | Something moves across a network, account or environment boundary                                                          |

**The third figure** is a kind above that the first two did not take, or any other kind of diagram that explains the
change better. When a change to app code also rewires infrastructure, it is a kind for an infrastructure change.

Before drawing, say in one sentence what the figure has to make obvious to its reader. Then pick the kind that makes
that clearest. The tables do not list every useful kind, so draw another kind, or combine two, when that explains the
change better.

- The feature explanation and the code walkthrough can tell one story twice on purpose, once in plain words and once in
  code names. Map a code flow once, as a code-flow map or as a sequence in code names.
- Name each lane for what it is, in plain words. A file import might use Upload form, Parser, Validator and Storage.
  A CLI feature might use Command, Library and the tool it drives.

### The step table

Number the steps on the code walkthrough, such as `W1` and `R1`. A step table follows a code-flow map and a sequence in
code names, with one row for each step ID and each box that has no ID:

| Step | What happens | Code | This PR |
| ---- | ------------ | ---- | ------- |
| R4 | Return the original order on retry | `orders/store.ts:42` · `findOrCreate` | changed |
| R5 | Send a confirmation for a new order | `orders/mail.ts:8` · `notify` | unchanged |

`Step` is the label the figure prints: a step ID, or the title of a box that has no ID. Labels that share their code
share a row. `Code` is `path:line` and the symbol, read from the reviewed head. `This PR` starts with new,
changed or unchanged, and adds a few words when only part of the row changed, such as "changed: the decoder".

The example locations are fictional. Link each real location to the lines at the reviewed commit in the source
repository where possible. Put the most important decision first and keep the figure's step IDs intact. When a
standalone code map helps without a diagram, use the same table without the Step column.

## Rules for every figure

- **Give every figure a heading and a caption.** The heading says what the figure shows about the change. The caption
  says what the change does, as plain statements about the system, such as "Both triggers end in the same place, so one
  rule sets the status".
- **Make all text explain the change.** Headings, labels, captions and notes explain the feature, the behaviour or the
  code. Nothing describes the figure itself: no purpose line, no name of its kind, no instructions for reading it. The
  one exception is a line that says what a colour marks, where the reader needs it.
- **Make every claim true of the code.** A box, an arrow label, a number in a caption, the order of the steps and who
  acts in each are all claims. So is each row of a table that follows the figure. Check each against the diff and the
  code, never against memory or a description. The plan and the ticket, when the branch has them, say what the
  change is meant to do, which the code cannot always show. Check a claim about intent against them. Where they
  contradict the code, the code is the source of truth. A claim about every case, such as "the server writes no row",
  has to hold on each route or entry point. Check it on each one, or narrow the claim to where it holds.
- **Make every arrow's meaning obvious.** An arrow can mean a call, the next step, data passed on or a change of state.
  Label the arrow, or join it to boxes that make its meaning plain.
- **Show what does not happen.** Draw the "no" branch of every decision, the input that changes nothing and the
  transition that is refused. It is usually the safety behaviour a reviewer most wants to see.
- **Invent all example data.** You can model it on a real case, but change every name, date, amount and identifier.
  Leave out personal information, secrets and sensitive identifiers.
- **Use colour wherever it makes the figure clearer.** Use as many colours as that takes. Give each colour one meaning.
  Say in the caption what a colour marks only when the reader needs that to tell parts apart. A part that is already
  labelled, such as a shaded band with its own heading, needs no explanation.

## How a figure is drawn

Decide what each figure must show before choosing a renderer. For publication or an explicit image request, use
the optional `archify` skill. Give it the chosen figure kind, the question, the relevant code at the reviewed head,
the actors, branches, exact step labels and outcomes. Keep the feature explanation free of code names. Use the
repository as the evidence source and a private temporary directory outside the checkout for the files.

For a chat-only draft, use inline Markdown unless the caller requested files. If Archify, validation, export or
attachment support is unavailable, use Mermaid for diagrams or fall back to tables and prose. Do not install tools
or delay publication for a figure.

## Render: check and export

1. Follow Archify's repository validation and browser checks. Export each full figure as a static PNG from the checked
   HTML viewer. Inspect it at reading size. Fix labels that leave their boxes, overlap other boxes or run off the page.
   For inline diagrams, check the diagram source and apply the same content checks below.
2. Read each PNG. Check that every arrow lands on its box, every decision has its "no" branch, and bold text is bold.
3. Read every piece of text on the page: labels, headings, captions and notes. Each one explains the feature, the
   behaviour or the code. Delete any that describes the figure.
4. Cover the code names and read each figure again. A figure that still says what the pull request does is about the
   feature. A figure that is now empty boxes is a file listing. Redraw it or drop it.
5. Compare the figures with the files from "What counts as the change". Every file with a behaviour change appears in a
   figure or in the step table.
6. Put the figures through the independent review below.

Follow the [placement and numbering rules](../SKILL.md#visuals). For rendered diagrams, `pr-create` attaches only
the verified PNGs. Keep HTML, JSON and validation files local. Reuse accurate attachments on updates. If only
the line numbers moved, update the step table without uploading the figure again.

### The independent review

Use the same independent reader as the [PR editorial review](../SKILL.md#editorial-review). Give the reader the
figure instructions below before the rest of the PR. If delegation is unavailable, perform these checks yourself.

```text
Review each supplied PNG or inline diagram with its heading, caption and tables against the change in `git diff <base>...<head>`. Change nothing.
<heading> Caption: <caption> Tables: <the tables that follow the figure>
Plan: <the plan's folder, or none> Ticket: <the ticket's title and description, or none>
1. Before you read the code, the plan or the ticket, write two or three sentences for each figure that say what the figure and its caption claim together. Note where one contradicts the other or leaves it unclear.
2. Then read the plan and the ticket, if there are any, and the diff and the code around it. Check every box, every arrow label and every effect in each figure, every statement in its caption and every row of its tables. Check what the change does against the code, and what it is meant to do against the plan and the ticket. Where they contradict the code, the code is right. In a sequence, check the order of the steps and who acts in each. List each one that is not supported, with the path:line that shows what the code does instead.
3. List each change in behaviour that no figure shows. Leave out tests, generated files and formatting.
Report your readings and the two lists.
```

- A reading that differs from what the figure is meant to say, or a figure and caption that disagree, means the pair is
  unclear. Redraw the figure or rewrite the caption.
- A box, a label, an effect, a caption statement or a table row that is not supported is settled by changing it, or by
  the `path:line`, or the line of the plan or the ticket, that supports it.
- A change in behaviour that no figure shows goes into a figure, the step table or the description's bullets.

Render and inspect any revised image again. Omit an image you cannot verify.

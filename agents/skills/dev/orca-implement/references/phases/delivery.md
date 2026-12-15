## Phase 9: PR

### Tear down run resources

Use only handles and ids recorded in `run-state.json`.

1. Resolve every recorded worker attempt's resources through Orca Orchestration. Record any retained
   or unresolved dispatch ids.
2. Clean up recorded browser resources and separately recorded terminals through [Manage
   terminals and
   worktrees](../orca-mechanics.md#70-manage-terminals-and-worktrees).
3. Remove each remaining task or QA worktree only after confirming no worker can still write there.
   Record confirmed removals and preserve unresolved resources.
4. Confirm cleanup using recorded identities only. Do not act on unfiltered resource lists.
5. Mark the integration worktree `retained`. Keep it for inspection or until the PR merges.
   Its later removal with `orca worktree rm` belongs to the human.
6. Set `cleanup.status` to `complete` when no removable resource remains. Otherwise set it to
   `partial` and record unresolved dispatch, terminal, browser and worktree identities.

### Check for work to deliver

Before preparing any artefact commit, compare the branch with `BASE_SHA`, excluding run
artefacts. Include inherited work intended for delivery. If there is no implementation diff
and the approved outcome is verified, finish locally with `status=no_change`. Complete the
summary, save the manifest, render the run page and explain the evidence to the human.
Skip the artefact commit, push and PR. If nothing is deliverable and the outcome is unmet
or unverified, follow the abort routine with `failed`.

### Decide PR readiness

Judge whether the delivered behaviour, verification evidence and review coverage justify
a ready PR. Open a draft if material work remains, significant findings are unresolved or
gaps leave material uncertainty about correctness or safety. Consider the coverage actually
achieved, including security and QA. A missing worker alone does not decide readiness.

Set `pr_draft` once and explain the decision in `summary.md`. Distinguish completed worker
assignments from what they verified. Identify missing lenses, unverified criteria and any
fixes that received verification without further review.

### Finalise and commit the run record

1. Finish `summary.md` and `review.html` using the templates. Record the implementation HEAD,
   delivery outcome, evidence and remaining work. Link the approved brief, plan and reviews.
   Copy selected, redacted visual evidence into `plan/assets/` with provenance. Preserve
   approved bytes and recheck document and asset receipts. Recover exact approved material from
   trusted copies if possible. Never publish a sensitive or altered approval snapshot.
2. Confirm no worker can still write, the expected branch and implementation HEAD are
   checked out, the index is clean and only selected artefacts differ. Save
   `implementation_head` and the
   run-relative paths of additional selected review images in `delivery_assets`.
   Run `python3 "$SCRIPTS/delivery.py" files "$RUNDIR"` and inspect the list and file
   contents for sensitive data or unintended changes before freezing the snapshot.
3. The selection must contain only `run-state.json`, `summary.md`, `review.html`, the
   approved brief and plan with their assets, selected review images and completed
   `review/review-r<ROUND>.md` and `review/qa-review.md` reports. Keep task packets and
   reports, `timeline.md`, `run-page.html`, raw screenshots and `scratch/` local.
4. Run `python3 "$SCRIPTS/delivery.py" prepare "$RUNDIR"` after confirming readiness.
   This checks Git and the receipts and freezes `run-state.json`. Use
   `python3 "$SCRIPTS/delivery.py" stage "$RUNDIR"` to stage and verify only the selected
   paths. Inspect the staged diff. Never include unrelated work.
5. Use `{commit-skill}` with a message file to commit the selected artefacts together.
   Run `python3 "$SCRIPTS/delivery.py" verify-commit "$RUNDIR"`. Confirm a clean worktree
   with `git status --porcelain`. Resolve discrepancies before publication. Keep the
   exclude entry and approved artefacts unchanged.

On resume compare HEAD with `implementation_head`. If equal, use `verify-index` for
already staged files. Stage only missing selections after reconciling any partial index.
Otherwise verify the existing commit. Never automatically unstage other changes.
For pre-v6 frozen runs reconcile manually using recorded history.

### Publish and verify the PR

Use `{pr-skill}` to publish only `<RUN-BRANCH>` and verify the remote HEAD against the final
commit before opening the PR against `base_ref`. Supply the readiness decision, approved
intent, verification evidence, unreviewed fixes, missing coverage and remaining work.
Lead a draft description with the material blockers, evidence and reasons.

Derive the sign-off from observed contributors to implementation commits still represented
in the PR, including fixes and simplification. Exclude review-only workers. If attribution is
uncertain, check the dispatch evidence and disclose remaining gaps. Never guess from routing.
Use this sign-off instead of the PR skill's sign-off:

```markdown
---
:space_invader: Built with Orca + {display names of every model that produced or fixed code in the
PR, deduplicated; omit effort levels}
```

Verify the actual PR, including its source, target, draft status and final head SHA. Resolve
errors within existing authority. On uncertainty, look up the remote branch and matching PR
before retrying. If blocked, retain the run, record the problem locally and tell the human
what remains. Never rebase, force-push or change targets to resolve a publication error.

After GitHub verification run
`python3 "$SCRIPTS/delivery.py" record "$RUNDIR" --url "$PR_URL"`.
The helper records the verified result locally and refreshes the page. Use
`verify-receipt` on resume and separately confirm remote state. Make no further
commits or pushes. The optional comment below is the only subsequent publication.

### Deferred simplifications

Recheck the simplification worker's deferred proposals against the delivered code. Drop
obsolete ideas, duplicates, nits and anything already covered in the PR. If any remain,
post one sanitised comment on the verified PR headed `## Deferred simplifications`.
Give each location, proposed improvement, benefit and reason for deferral. Include a brief
example or diff only when it helps. Keep these suggestions out of the PR description.

Check existing comments before retrying and verify the posted comment. If posting fails,
report the limitation without treating the PR as failed. Return the PR URL, what changed,
what review and QA fixed, remaining risks and anything unverified.

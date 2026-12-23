---
name: merge-prs
description: Review GitHub PRs or GitLab MRs in parallel, squash each into a shared integration branch in order, then review and merge the batch with a merge commit. Reuse reviewed heads and squash single requests directly.
---

Read PR/MR numbers from the user's request and preserve their order. With no numbers, select
the user's open, non-draft requests, oldest first. Explicitly invoking this skill authorizes
resolving conflicts, pushing critical fixes and test repairs, creating and publishing
integration branches and requests, merging batches or single requests, closing verified
originals with links and removing eligible remote branches. Do not ask again before merging.
Automatically remove eligible temporary worktrees and local branches created by this run
under step 7. Record each absolute path, branch, request and initial SHA at creation.
Track verified remote heads after pushes, before any remote branch deletion.

## Git server

Identify the repository and `origin` host. Use `gh auth status --hostname <host>` for GitHub
(including Enterprise), or `glab auth status --hostname <host>` for GitLab (including
self-hosted). A self-hosted GitLab URL need not contain "gitlab". Pass the selected repository
and host explicitly when CLI defaults might target another repository. If neither CLI is
authenticated for the host, ask the user to log in and stop.

Examples below use GitHub. On GitLab, use equivalent MR APIs and commands, and tell each
worker the host, repository and request type. In particular:

- Post the review marker as a plain MR note through
  `glab api -X POST "projects/:id/merge_requests/<n>/notes" -f body=<text>`.
- Treat `detailed_merge_status == "requested_changes"` as changes requested.
- Review the checked-out MR against its fetched target branch using the same Codex workflow.

## 0. Pick requests

If numbers were supplied, use those in order. Otherwise use:

```bash
gh pr list --state open --author @me --search '-label:reviewing -is:draft' --json number,title --jq 'sort_by(.number)'
```

Paginate if necessary so the default CLI limit does not silently omit requests. On GitLab,
list the authenticated user's open, non-draft MRs without the `reviewing` label and sort by
creation time. If none qualify, report that and stop.

## 1. Triage and claim

For each PR read:

```bash
gh pr view <n> --json number,title,body,state,isDraft,mergeable,reviewDecision,statusCheckRollup,headRefName,headRefOid,baseRefName,labels,files,comments
```

Read the description before deciding whether another review is needed. It can contain completed
review evidence as well as the request's intent, validation and known limitations. On GitLab,
fetch `description`, `sha`, changed files and all MR notes with the corresponding fields.

Skip closed requests, drafts, changes requested and requests already labelled `reviewing`.
Keep requests with merge conflicts eligible: resolve them on the integration branch for batches. If
mergeability is still being computed, refresh it before deciding; report unresolved state
rather than assuming the request is mergeable.

Ensure a `reviewing` label exists without overwriting its existing metadata. Recheck the
request before adding it with `gh pr edit <n> --add-label reviewing`. This label is an advisory
claim, not an atomic lock; avoid concurrent runs on the same requests. Record every claim this
run added, and release it in step 6 even if the run fails or is interrupted.

## 2. Plan the batch and check review evidence

Process contiguous groups with the same repository and target branch in the selected order.
Keep different targets separate. Fetch the latest target at the start of each group. Record
its SHA and each source repository, branch, target and head SHA. Check repository merge rules
and required approvals. Never route around protections, requested changes or mandatory checks
by using an integration request. If policy forbids the batch, report the blocker.

For two or more eligible requests, use steps 3–5. For one, use the single-request path below.
Identify existing integration requests by their linked source list and branch before starting.
Never treat an integration request as a source or send it through the single-request path,
even when selected alone. Resume it only after verifying its recorded sources, commits and
target against the current selection and remote state. Otherwise report it and stop that group.

Accept either a comment's exact first line or an exact
standalone line in the request description: `Reviewed at <current head SHA>`. The description
marker must start the body or follow a blank line, outside quotes, code and HTML blocks.
This boundary avoids treating lazy quote/list continuations as completed reviews. The SHA
must be the full current 40-character head. A description can record review evidence like this:

```text
Reviewed at 0123456789abcdef0123456789abcdef01234567
Codex review against origin/main; critical fixes verified
```

This example is a template, not evidence for another SHA. Vague claims such as "reviewed",
abbreviated or older SHAs, blockquotes, fenced examples and HTML examples/comments do not
certify the current head. Put a blank line between a review heading and the actual marker.
Existing descriptions without a full-head marker need review once; when completing that
review, post the standard comment marker below so later runs can reuse it.

Save fresh GitHub request JSON and check it with this skill's helper:

```bash
gh pr view <n> --json headRefOid,body,comments > <request-json>
python3 <skill-dir>/scripts/review_evidence.py <request-json>
```

The helper returns `reviewed` and its `source`; an error means evidence is unavailable,
never approval to skip review. Fetch and combine all comment pages if the CLI truncates
them. For GitLab, provide an object with `sha`, `description` and the complete `notes` array
(each note has `body`). Use the request's freshly fetched head in either format.

For a batch, review only sources missing valid evidence. Record overlapping files between
sources and with target changes since each merge base for the combined review. Neither overlap
nor conflicts invalidate evidence for an unchanged source. Do not update source branches
to incorporate the target or earlier requests.

## 3. Review missing source heads in parallel

Create an isolated Git worktree and unique local branch for each source needing review.
Fetch the exact head (including forks) and verify HEAD. Leave the user's checkout untouched.
When delegation is available, launch independent workers in parallel. Give each its absolute
worktree path, host, repository, request number, pinned base and head, and actual push
destination. Run all commands in the assigned worktree. Otherwise work sequentially.
Inspect worker diffs, findings and checks before including them.

Apply these rules to both source and integration reviews.

- Read repository instructions and request descriptions. Run Codex built-in review against
  the pinned target, e.g. `codex review -c model_reasoning_effort='"high"' --base <base-sha>`
  or the equivalent built-in host review. If unavailable, block and report it.
- Fix only critical correctness, security, data loss, migration, build, test and integration
  problems. Run repository-prescribed checks and rerun affected checks after repairs.
  Repair unrelated failures when intent is clear and report them separately. Never weaken
  assertions or disable checks. Stop when a material design decision cannot be resolved.
  During source review, defer issues specific to combining branches to step 4.
- Review fixes and verify the final diff. Commit and push necessary source fixes to the
  actual head branch only. Keep integration repairs on the integration branch. Never
  force-push. Report rejected pushes, missing permissions and unresolved failures.
- For each successful review, verify that the remote request head equals the exact reviewed
  worktree SHA before posting a comment with first line `Reviewed at <SHA>` and second line
  naming the review and checks. Use `gh pr comment <n> --body-file <file>` or a GitLab note.
  Never certify a different commit or transfer source markers to an integration request.

## 4. Assemble and review one integration branch

1. Confirm all included sources are eligible and reviewed at their pinned heads. Skip and
   report blocked sources and dependents before assembly. If none remain, release claims
   and report. If only one remains, use the single-request path. Fetch every included head,
   including forks and previously reviewed sources, and verify each SHA against the plan.
   Create a fresh isolated worktree with a unique branch such as
   `merge-prs/batch-<run-id>` from the fetched target SHA.
2. In order, start clean and run `git merge --squash <reviewed-source-sha>` for each source.
   Inspect conflicts against both sides, request intent and tests. Preserve intended behavior
   from earlier changes and the incoming request. Stage resolutions, inspect the staged diff
   and commit once per source with its number, title and full SHA. Record the resulting
   commit and resolved paths. Stop on ambiguous resolutions, unexpected merge errors or
   empty diffs and investigate before continuing. Never silently drop a request.
3. Run **one combined Codex review** of the whole branch against the pinned target using
   step 3. Check every conflict resolution, overlapping files, changed APIs, migrations,
   dependencies and regressions across requests. Run the full repository test suite and
   required checks. Commit any integration fixes separately and verify them. Six unchanged
   reviewed sources require zero new source reviews and one combined review on a clean run.
4. Push the integration branch and open one PR/MR against the original target. Link each
   original with its pinned SHA and squash commit in order. Include resolutions, checks and
   fixes. Avoid automatic closing keywords. Claim the integration request too, record the
   review marker per step 3 and verify it with the helper. Wait for required integration
   CI using bounded polls of `gh pr checks <n> --watch` or GitLab pipelines. Report missing
   checks, infrastructure blockers and pending approvals. Repair build or test failures on
   the integration branch and repeat combined review, verification and CI for changed code.

## 5. Merge and verify

Immediately before merging, recheck eligibility, head SHAs, targets, exact review evidence,
required checks and approvals for the batch and all sources. Ignore only this run's claims.
Stop if any required gate is unmet or a request becomes ineligible. Refresh the target SHA.
If a source changes, reassess that source and rebuild in order from a clean target
on a fresh branch. If the target advances, merge it into the integration branch, resolve
conflicts there and update the pinned target SHA. Repeat combined review, tests and CI after changes,
reusing unchanged source reviews. Never accept unexpected integration commits or overwrite others' work. Report stale
integration requests and stop on repeated movement.

Merge the integration request with a **regular merge commit**. On GitHub use
`gh pr merge <batch> --merge --match-head-commit <reviewed-batch-sha>`. On GitLab verify
the project uses merge commits and allows disabling squash, then use the merge API with
`sha=<reviewed-batch-sha>` and `squash=false`. Do not squash, rebase or fast-forward the
batch. If a required queue cannot guarantee the merge method, stop before enqueueing.
If blocked by policy, report it. A queued merge is pending. Wait for server confirmation
and verify the merge commit has the expected target and reviewed integration head as parents
and is reachable from the fetched target. Report any mismatch and halt cleanup.

Only after verification, recheck each original's head and target. Leave changed requests open
and flag them for follow-up. Link unchanged originals to the merged integration request and
their corresponding squash commits, then close any still open. Distinguish originals closed
as included from server-confirmed merges. Report any failed closures.

### Single request

For a standalone request, preserve direct squash merging. Fetch its current target and head. If behind, update its branch.
Resolve conflicts by merging the fetched target in an isolated worktree, then verify and push.
Review per step 3 if the head changed, evidence is missing or files overlap target changes.
Wait for required CI, repair failures and repeat review and checks after changes. Recheck
eligibility, target, exact review evidence and passing checks before using
`gh pr merge <n> --squash --match-head-commit <reviewed-head>` or
`glab mr merge <n> --squash --auto-merge=false --sha <reviewed-head> --yes`.
Confirm the server reports merged. Respect protections and report queued merges separately.

## 6. Release claims and report

After confirmed inclusion and closure or direct merge, delete eligible remote source and
integration branches through the hosting API only when permitted, still at the recorded
head, unprotected, non-default and unused by other open requests. Handle local cleanup separately in step 7.
On every exit, including failure or interruption, remove only the `reviewing` labels added
by this run. Report failed releases.

Report the integration link, reviewed SHA, checks and confirmed merge commit or blocker.
Give a table per source with review reused or performed, source SHA, squash commit,
conflicts, critical fixes, checks and final disposition. Identify remaining open requests.

## 7. Automatically clean up temporary worktrees and branches

After workers finish, clean up each successful request without asking for confirmation,
including successful groups when a later group fails. Only consider worktrees and local
branches recorded at creation by this run. Never sweep older worktrees or touch the user's
checkout. Keep blocked, skipped, pending, superseded or unverified work for recovery.

1. Require a confirmed direct merge or verified batch inclusion and original closure.
   For an integration worktree require the verified batch merge. Record the final tip and
   require it to equal the reviewed SHA previously verified on the remote for that request.
   A squash merge alone cannot prove that a local branch has no unpushed work.
2. Recheck the exact path, branch and tip with `git worktree list --porcelain`. Skip locked
   worktrees and active Git operations. Inspect
   `git -C <path> status --porcelain --untracked-files=all --ignored`. Allow only ignored,
   disposable build or test outputs known to have been generated by this run. Preserve both
   resources for any other changes, untracked files, failed checks or uncertain ownership.
3. From outside the worktree run `git worktree remove <path>` without force. If it fails,
   leave the branch intact. After success, confirm no worktree uses the branch and its tip
   is unchanged. For these temporary branches only, use
   `git update-ref -d refs/heads/<branch> <verified-tip>` so a concurrent tip change prevents
   deletion even when the source was squash-merged. Never retry a refusal with force.
4. Report removed paths, branches and tip SHAs, plus anything retained and why.

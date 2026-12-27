---
name: cleanup
description: Plan and selectively remove stale Git worktrees, local branches and remote branches in one repository or across all projects. Shared by cleanup-mac and cleanup-windows. Supports GitHub, GitLab and plain Git.
---

# Git cleanup

- **repo path**: default to the repo containing the original working directory.
- **--all-repos** or "all projects": inventory repositories across project roots.
  Use this mode for full Mac and Windows cleanups. Honor narrower roots and exclusions.
- **--days N**: a branch or worktree with no commit in N days counts as inactive. Default 90.
- **--dry-run**: build and show the plan, delete nothing.
- **--local-only** / **--remote-only**: limit the run to worktrees plus local branches, or to
  remote branches.
- **--all-authors**: also offer remote branches whose tip commit someone else authored. By
  default only your own remote branches are candidates.

Show the plan and obtain approval (step 5) before deleting anything. Keep a dry run
read-only. Use `git --no-optional-locks` for inspection and avoid lazy object fetches.

## Discover repositories in all-repos mode

Use the requested roots. Otherwise start with existing `~/Projects` (on Windows,
`$HOME\Projects`), `$HOME\source\repos` on Windows and known local project directories
from the user's workspace. State coverage and gaps. If no roots are known, ask for
them. Avoid crawling entire drives, home directories or network shares.

Run the read-only helper from this skill's directory with absolute physical paths
to stable, trusted local project roots. Use `py -3` on Windows if available.

```sh
python3 scripts/find_repos.py "$HOME/Projects"
```

Read the JSON even on partial failure (exit 1). Without Python, walk directories
recursively using native tools. Include nested checkouts with a `.git` **file or
directory**. Skip links, junctions, Git internals, `node_modules`, `.venv` and
`__pycache__`. Set submodules, broken registrations and unreadable paths aside.
Group by `git rev-parse --path-format=absolute --git-common-dir`. Confirm membership
with `git worktree list --porcelain -z`, including main and linked paths outside
the roots. Flag those paths in the plan and honor explicit path limits.

Run steps 1–3 once per common directory. Keep separate clones distinct locally,
but list each remote ref once per verified hosting project and push destination.
Respect protections and kept worktrees across all clones. Collect one plan for
the entire run. Report failures per repo and continue with independent repos.

## 1. Find the repo and its git server

1. Use `git -C <repo path> rev-parse --show-toplevel`. Keep track of the original session
   checkout even when running from the main worktree (first entry in the worktree
   list). Skip invalid or untrusted repositories.
2. Pick the remote: the one the default branch tracks, else `origin`, else the only remote. With no
   remote, skip everything remote and say so.
3. Pick the tool for the remote's host: `gh` if `gh auth status --hostname <host>` succeeds
   (GitHub, including Enterprise), else `glab` if `glab auth status --hostname <host>` succeeds
   (GitLab, including self-hosted, whose URL often doesn't say "gitlab"). Otherwise use plain git:
   report unknown PR/MR state and protections. For GitHub or GitLab, suggest logging in.
4. Use `git ls-remote --symref <remote> HEAD 'refs/heads/*'` to identify the live default
   and tips. Outside audits and dry runs, refresh trusted remotes with
   `git fetch --no-prune --no-tags --no-recurse-submodules <remote>`.
   Compare tracking refs to live refs. Ignore stale tips, infer gone upstreams from
   the live list, and skip classifications that need unavailable objects or data.
5. Use the verified default tip as `<default>`. Without a remote use the confirmed
   local default (usually `main` or `master`). Skip ambiguous defaults or destinations.
   For remote deletion require a single push destination matching the inspected
   repository. Check all push URLs and skip mirror remotes.

## 2. Gather what the server knows (GitHub / GitLab only)

For each host and project, request paginated JSON in bulk. Get your login, protected
branches and all open, merged and closed PRs/MRs with source repository, branch,
head SHA, target, number, author and dates.

Match requests by source repository and branch, including forks. Protect open requests
even if a newer one closed. Otherwise use the latest matching request. Match protection
globs such as `release/*`. Report missing data and keep uncertain items out of bulk
selections. Skip remote deletion if required protection or request checks fail.

## 3. Classify candidates

**Never a candidate**, whatever else holds: the default branch, the branch checked out in the main
worktree, the branch checked out where this session is running, protected branches, `HEAD`, any
branch with an open PR/MR, and any branch checked out in a worktree that is being kept.

A branch is **merged** when any of these holds:
- `git merge-base --is-ancestor <branch> <default>` succeeds (merge or fast-forward).
- A merged PR/MR covers the exact tip or a descendant. Confirm its merge result
  reached the default branch, including when it targeted a different branch.
- for a plain Git squash, compare the patch ID of the diff from the merge base to the
  tip with individual default-branch patches (`git patch-id --stable`). Treat a match
  as a lead. Verify the actual combined changes before calling it merged.

### Worktrees

From `git worktree list --porcelain -z`, skip the main worktree and the one this session runs in.
For each other worktree record: path, branch (or detached SHA), last commit date, and:
- **dirty**: tracked changes or untracked files in `git --no-optional-locks -C <path> status --porcelain -uall`.
  Also inspect ignored files with `git ls-files --others --ignored --exclude-standard`.
  Separate verified rebuildable output from unique data like `.env`, screenshots and demos.
  Keep nested repositories, mounts and uncertain contents out of bulk removals.
- **unpushed**: commits absent from every verified live remote tip. Feed the worktree
  tip and negated live tips to `git rev-list --stdin`. Stale tracking refs can hide
  unpublished work. In a repo with no remote, report push status as unavailable.
  Check reachability from retained local refs instead. Flag commits that would
  lose their last ref for individual review, including detached tips.
- **locked** or **prunable** in the porcelain output.
- **in use**: active sessions or builds, or changes in the last hour to the index
  (`git rev-parse --path-format=absolute --git-path index`) or nearby files. Check
  timestamps with native tools such as `find` or PowerShell `LastWriteTime`.

Categories:
- **Gone**: prunable and confirmed missing on accessible storage. Keep disconnected
  drives, broken links, locked entries and paths with surviving files for review.
- **Merged**: its branch is merged (or detached at a commit already in `<default>`), clean,
  with no unpushed commits, not locked, not in use.
- **Inactive**: last commit older than `--days`, clean, with no unpushed commits, not locked,
  not in use.
- **Needs a look**: any risk above overrides a merged or inactive classification.
  Offer only individually. Exclude protected and open-request worktrees throughout.

### Local branches

From `git for-each-ref refs/heads --format='%(refname:short)|%(upstream:short)|%(upstream:track)|%(committerdate:iso-strict)|%(objectname:short)'`,
excluding the never-candidates and branches used by kept worktrees:
- **Merged**.
- **Upstream gone and PR/MR merged**: the live upstream is absent and the squash check
  or server state says merged.
- **Closed unmerged**: its PR/MR was closed without merging.
- **Upstream gone, not merged**: the live upstream is absent without merge evidence.
  The work may exist only here. Put it under "needs a look".
- **Inactive**: no upstream or not merged, last commit older than `--days`, with the count of
  commits not in `<default>` (`git rev-list --count <default>..<branch>`).

Show each eligible branch tied to a proposed worktree removal as a separate dependent
row. Keep branches of review-only worktrees out of group selections. Retain the
branch unless both rows are selected and worktree removal succeeds.

### Remote branches

From `git for-each-ref refs/remotes/<remote> --format='%(refname:lstrip=3)|%(committerdate:iso-strict)|%(authoremail)|%(authorname)|%(objectname:short)'`,
excluding the never-candidates:
- **Merged**, **closed unmerged** and **inactive** as for local branches.
- Unless `--all-authors` was given, keep only branches whose tip author email matches
  `git config user.email` or whose PR/MR author is your login. Say how many other people's stale
  branches were left out, so the user can rerun with `--all-authors`.
- Use the live remote tip for each check, even when a same-named local branch exists.

## 4. Show the plan

Use stable row numbers unique across repositories and kinds (worktrees, local branches,
remote branches). For a large run, link the detailed plan and summarize it in chat.
Include repository, kind, name or path, tip, category, date, age, PR/MR number
and state, author, commits ahead and all risk flags. Order rows by category, safe
first. End with totals per category. If there is nothing to clean, say so and stop.

State which groups are recommended, which require separate review and what a
local-only selection covers. Include ignored files lost with a worktree. With
`--dry-run`, stop here.

## 5. Ask

Ask the user in chat to approve specific row numbers or named groups from the plan, for
example "Local: merged (12)" or "Remote: closed unmerged (3)". State which data each selection
would delete. Keep "needs a look" items individually selectable and explain their dirty,
unpushed, locked or active status. Wait for their answer. Silence gives no approval. A Codex
question tool that disallows permission requests is not suitable for this deletion approval.
Follow row additions and exclusions exactly. Delete nothing that was not chosen.

If the user has already approved a concrete plan in this session, use that authorization rather
than asking again; candidate discovery alone is not a concrete deletion plan.

## 6. Delete, in this order

Recheck each selected item's repository, exact path or push URL, tip, merge evidence,
live reachability, worktree status (including ignored files and activity), protection
and open requests immediately before deletion. If anything changed or a required
check fails, skip the item and its dependents. Never extend approval to new items.

Record repository, ref or path and full tip SHA before deletion. While objects remain,
refs can be restored with `git branch <name> <sha>` or `git push <remote> <sha>:refs/heads/<name>`.
SHAs cannot restore ignored or uncommitted files.

1. **Worktrees**: preview `git worktree prune --dry-run --verbose`. Prune only if
   the entire set matches approved gone entries and registrations are stable. Otherwise
   skip pruning. Use `git worktree remove <path>` for each chosen live checkout.
   If it refuses (dirty, locked), report it and move on. Use `--force` only for a
   worktree the user explicitly chose from "needs a look" knowing it is dirty.
   Never use `--force --force` for a locked one unless the user says so.
2. **Local branches**: `git branch -d <branch>` for ones git sees as merged, `git branch -D <branch>`
   for the chosen squash-merged, closed or inactive ones (git cannot see those as merged).
3. **Remote branches**: delete each selected branch conditionally at its approved tip:
   `git push --force-with-lease=refs/heads/<branch>:<approved-sha> <remote> :refs/heads/<branch>`.
   This prevents deleting commits pushed after the plan was approved. If the server rejects
   one (changed tip, protected, no permission), report it and go on. Never retry without the lease.
   A branch that was already gone on the server is fine; drop it from the report's error list.

If a step fails for one item, continue independent work. Never retry a refused deletion with a
stronger flag on your own.

## 7. Report

Re-list worktrees, local refs and applicable live remote heads to verify the result.
Summarize by repository and kind with deletions, skips, failures and coverage gaps.
Include the recovery list (repository, name or path, full SHA) and remaining review items.

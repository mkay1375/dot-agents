# Project storage and repository cleanup

## Full Mac or Windows cleanup

Read and apply the [shared Git workflow](../SKILL.md) in `--all-repos` mode.
Use the user's project roots or the defaults there. List registered linked
worktrees even outside the project roots and show their exact paths. Respect
explicit limits on which paths to inspect or clean. Review
generated files across those checkouts as a separate storage option.

Give one combined summary, with distinct selections for storage, worktrees, local
branches and remote branches. Never count artifacts twice when a whole worktree
is also listed. A storage selection leaves every checkout and ref intact. Git
deletions follow the numbered Git plan, including its rechecks and recovery list.

## Targeted requests

- For a space audit, measure without changing repositories, fetching or pruning.
  For "which worktrees can go?", use the Git workflow in `--dry-run` mode, limited
  to the requested worktrees. Show their sizes and preserve branches.
- For artifact cleanup, inspect only the selected projects or worktrees. Keep
  worktree removal, branch deletion and unrelated storage out of scope.
- For Git cleanup alone, use the [shared Git workflow](../SKILL.md) with the
  requested scope. Skip disk maintenance.

## Generated files

Check large build directories inside main checkouts, linked Codex worktrees and
temporary development folders. Examples include Rust/Tauri `target` directories,
Android builds, frontend output, `node_modules`, Python virtual environments,
Unity `Library` and Unreal `Intermediate`. Identify the actual build owner and
output path. Explain rebuild costs and separate dependencies from build caches.

1. Record `git --no-optional-locks status --porcelain=v1 -uall` from the owning
   checkout. Use `git check-ignore -v -- <path>` and `git ls-files -- <path>`
   with literal repo-relative paths to confirm ignored output and no tracked files.
   Inspect contents for unique work, local configuration, nested repositories,
   shared caches, links and mounts. Ignored status alone proves nothing about safety.
   Outside Git, require independent evidence that the output is reproducible.
2. For inactive worktrees, keep main, current, dirty, locked, recently used and
   open PR/MR checkouts out of the group. Check for live builds, tests, editors,
   open handles and recent writes, including in temporary folders. Skip uncertainty.
3. Immediately before cleaning, repeat checks on the exact selected targets.
   Use a scoped native clean only if its effective output paths match the selection.
   Avoid blanket `git clean` and recursive name-based deletion. Compare Git status
   afterward, verify checkout and branch identities, and report measured savings
   and anything skipped.

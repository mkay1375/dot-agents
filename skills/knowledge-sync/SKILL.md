---
name: knowledge-sync
description: Set up, use, or troubleshoot the Knowledge Sync Obsidian vault at ~/Knowledge. Also use when a project yields a verified lesson worth reusing across projects.
---

# Knowledge Sync

Use one clone per OS user. On every system the vault belongs directly in the current user's home directory at `$HOME/Knowledge` (Windows PowerShell also supports `$HOME`). Keep it separate from project checkouts and worktrees.

## Set up or locate the vault

1. Check the home directory first. If `Knowledge` exists, confirm it is the Git root for `mkay1375/Knowledge` on `main`. Preserve existing files and report a mismatched checkout. Never clone over it or nest another copy inside it.
2. For setup on a new machine, configure Git identity and GitHub HTTPS authentication through the system credential helper. Clone once with the following command in a POSIX shell or PowerShell.

   ```sh
   git clone --branch main https://github.com/mkay1375/Knowledge.git "$HOME/Knowledge"
   ```

3. Read the vault's `AGENTS.md` and applicable folder instructions. Check `git -C "$HOME/Knowledge" status -sb`. For questions, search relevant notes and cite their vault-relative paths. Read-only requests need no commits.
4. For desktop sync on macOS or Windows, use Git 2.38+ from macOS Command Line Tools or a standard Git for Windows installation. Open the clone root as an Obsidian vault. Verify the trusted plugin under `.obsidian/plugins/knowledge-sync/`, then enable **Knowledge Sync** in **Settings → Community plugins**. Disable any previous Knowledge Sync worker or competing sync service for this vault.
5. Click the status bar and choose **Sync now**. Confirm that `.sync/status.json` is Git-ignored and its `lastSuccess` advances. Agents can use Git on any system without running Obsidian.

## Capture knowledge shared across projects

When project work yields an interesting, verified lesson useful in another project, also save it under `~/Knowledge/Auto Added/`. Create the folder when first needed. Keep project-specific documentation with its project.

- Search the vault first. Update a related note in `Auto Added` or create a descriptive Markdown file such as `Auto Added/git/Retrying a failed push.md`. Link related notes with Obsidian wiki links. Skip duplicates.
- Record the problem, when the lesson applies, the solution, how it was verified, and any limits. For example, explain how retrying a specific commit prevents publishing someone else's later commit. Skip routine task logs and untested guesses.
- Generalize the lesson. Omit credentials, customer data, confidential project details and proprietary source. Respect project sharing rules and read-only requests. If sharing is unclear, leave the material in its project and ask before transferring it.

## Publish agent edits

Work inside the vault for these Git operations. Keep its commits separate from the project's branch and PR.

1. Before editing, inspect status, staged and unstaged diffs, and remote changes. Fetch `origin/main` and fast-forward when safe. Stop for another author's staged work, unpublished commits or overlapping edits.
2. Preserve note language, frontmatter, attachments and links. Review each changed file. Stage only your intended paths and commit related changes with a meaningful message. Avoid bulk staging.
3. Pull before pushing. Prefer `git pull --ff-only origin main`. If histories diverge, preview the merge with `git merge-tree --write-tree HEAD origin/main` and merge only a clean result with your changes committed. Stop on conflicts. Never force-push or rewrite history.
4. Push your own commit with `git push origin HEAD:main`. Fetch again and verify the recorded commit is an ancestor of `origin/main`. Report the note paths and any failed push with its local commit ID. Never rely on Obsidian to publish agent work.

## Understand sync status

While the vault is open, the plugin pulls at startup and every five minutes. It publishes Markdown editor changes after two quiet minutes and retries its own failed pushes. **Sync now** runs immediately. For attachments, deletions or changes outside the editor, use **Review local files** and select only files you own. Selection commits entire files.

If a check is over ten minutes late, inspect the status bar, `.sync/status.json`, local logs and Git status. Check connectivity, credentials and staged work. Resolve the cause before retrying. A green indicator alone does not confirm that an agent commit reached GitHub.

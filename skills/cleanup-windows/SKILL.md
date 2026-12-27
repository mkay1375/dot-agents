---
name: cleanup-windows
description: Audit Windows drive usage, clean selected caches and old JetBrains plugins, and compact Docker Desktop or WSL2 virtual disks. Full Windows cleanups include Git worktrees and branches across all project repositories.
---

# Windows cleanup

By default, a full cleanup includes storage and [Git cleanup](../cleanup/SKILL.md)
across all project repositories (`--all-repos`). Follow the [project guide](../cleanup/references/projects.md)
to separate build artifacts from worktrees and branches. Keep targeted requests
within the named scope. `--dry-run` stops at the plan.

## Measure before changing anything

Treat "why is C: full?" and "what can I safely clean?" as read-only. Use the requested
drive or default to the Windows system drive. Record free and total bytes with
`Get-PSDrive -PSProvider FileSystem`. Run the bundled PowerShell script from this
skill's directory, passing one absolute local drive path per call. Start broad, then drill down.

```powershell
.\scripts\Measure-Storage.ps1 -Path "$env:SystemDrive\"
.\scripts\Measure-Storage.ps1 -Path $env:LOCALAPPDATA -Top 20
```

The script ranks immediate children by logical bytes including descendants. It skips
detected reparse points and reports incomplete reads. Scan stable trees only.
Concurrent changes to ancestor paths can invalidate the checks. Avoid summing multiple levels, hard links,
or guest data and its host disk. Sparse files, compression and inaccessible paths can
explain discrepancies. Report GiB consistently (bytes / 1GB in PowerShell).

Present a short ranked list with measured sizes, tradeoffs and stable group names so
"clean the green list" refers to exactly that list. Keep the user's exclusions across
follow-ups. If cleanup scope is unclear, ask which groups to remove. A specific request
authorizes those items only. Recheck the paths, sizes and active users before acting.

## Choose targets

- **Green candidates** include verified rebuildable caches, obsolete patch downloads
  and old diagnostic logs or dumps no longer needed. Check npm and pip cache locations
  using their CLIs. Prefer their cache commands when the complete scope is approved.
  For Chromium-based apps target only verified HTTP and code caches. Preserve profiles,
  cookies, site storage, offline content and sessions. Allow for slower first launches,
  downloads and shader recompilation.
- **Review separately** before removing downloads, archives, Recycle Bin contents,
  plugins, toolchains, offline dependencies, browser test binaries or build outputs.
  Check for ongoing work and unique files even under Temp or /tmp. A directory named
  Cache or LocalCache can contain an entire application. Never blanket-clear it.
- **System-managed** storage includes WinSxS, Installer, update files, page files,
  restore points and hibernation. Use supported Windows maintenance controls for
  specifically requested changes. Explain feature loss before changing settings.

For JetBrains, match installed products to `dataDirectoryName` in each
`product-info.json`. Check Toolbox, custom locations, running IDEs and configured
path overrides. Install folder names can survive upgrades. Keep current and uncertain
versions. For confirmed obsolete versions inspect these locations separately.

| Under the version directory | Scope |
| --- | --- |
| Local AppData JetBrains | caches, index, global-model-cache, tmp/patch-update, old logs and downloaded plugin ZIPs |
| Roaming AppData JetBrains | plugins only when explicitly selected |

Keep settings, LocalHistory, projects and non-cache browser data. Verify a replacement
IDE has the needed plugins or flag the need to reinstall before removing older copies.

## Clean and verify

Use native cleanup tools or an explicit list of exact targets. Resolve each absolute
path against the approved root, reject unexpected locations, links and junctions in
ancestors or descendants, and use literal paths. Skip locked files. Ask before
interrupting active sessions or risking unsaved work unless already authorized.
Close apps normally and reopen only those you closed. Respect policy denials.

Rescan the selected paths and measure host free space again. Report removed bytes,
remaining skips, protected items and any service that did not recover. Distinguish
cache estimates from the actual free-space delta, which can include unrelated changes.

## Docker Desktop and WSL2

1. Locate the specific VHDX using Docker's configured disk location or the matching
   WSL registration (distribution name and BasePath). Measure its host file and
   check guest usage separately. Verify the Docker context, endpoint and builder
   are local before using `docker system df` or pruning. Use `df -h /` and
   `du -xhd1 /` inside the requested Linux distribution.
   Cross-check mounts. Avoid starting stopped guests or engines for an audit without
   permission.
2. For approved build cache removal, inspect the builder and all its nodes with
   `docker buildx inspect <name>`. Stop if any endpoint is remote or uncertain.
   Measure with `docker buildx du --builder <name>`, prune only the approved scope
   with `docker buildx prune --builder <name>`, then repeat the same measurement.
   Keep the verified context and builder fixed throughout. Check the prompt and
   avoid system-wide prune, images, containers and volumes. Guest deletion alone
   may leave the host disk unchanged.
3. For requested compaction, check running containers, auto-removal, mounted data,
   WSL jobs and temporary work that a restart might erase. Resolve interruption and
   data-loss risks with the user first. Preserve unrelated work. If supported, trim
   only the verified guest filesystem with `fstrim -v <verified-mountpoint>` before stopping it.
4. Stop only the necessary services. Docker integration may restart Ubuntu. Check
   again before escalating to a wider shutdown, which affects every distribution.
   Verify the exact dynamic disk is detached and remains offline. Never delete,
   truncate, unregister or recreate it. Use elevated DiskPart interactively with only
   `select vdisk file="<verified absolute VHDX path>"`, `compact vdisk` and `exit`.
   Stop if identity, permissions or exclusive access are uncertain.
5. In a finally block after the disk operation ends, restore the previous running
   services even on failure. Verify engine connectivity, guest startup, important
   preserved data, VHDX size and host free space. Report interrupted sessions
   separately since restarting services does not resume their jobs.

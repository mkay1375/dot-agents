---
name: cleanup-mac
description: Check Mac disk usage, explain changes in free space and clean selected macOS caches, developer build artifacts and Docker Desktop data. Full Mac cleanups include Git worktrees and branches across all project repositories.
---

# Mac cleanup

Treat "what's taking up space?", "how much can I free?" and follow-up checks as
read-only.

By default, a full cleanup includes storage and [Git cleanup](../cleanup/SKILL.md)
across all project repositories (`--all-repos`). Follow the [project guide](../cleanup/references/projects.md)
to separate build artifacts from worktrees and branches. Keep targeted requests
within the named scope. `--dry-run` stops at the plan.

## Measure and compare

Record the requested volume, defaulting to `/System/Volumes/Data`. Use the same
source and units before and after. For APFS use `APFSContainerSize` and
`APFSContainerFree` from `diskutil info -plist <mount> | plutil -p -`.
Used space is their difference across the shared container. For other filesystems
use `df -k <mount>`. Compare with the last measurement in the chat when available.

From this skill's directory, rank immediate children, including hidden files, then
drill into large entries. Scan stable local paths only.

```sh
python3 scripts/measure_storage.py "$HOME" --top 20
python3 scripts/measure_storage.py /private/tmp
```

The script reports allocated bytes, counts a hard link once per scan and skips links
and other devices. Use physical paths such as `/private/tmp`. Report partial reads
and exclusions. If Python is unavailable, use `du -Pkxd 1 <directory>` and check
large individual files with `du -Pk <file>`. Respect macOS privacy restrictions.
Avoid adding parent and child totals, virtual disk capacity and contents, or counting
APFS clones as independently reclaimable. Snapshots can retain blocks after deletion.

## Identify what can go

- Inspect `~/Library/Caches`, `~/.cache`, `~/Library/Developer`, `~/Library/Application Support`,
  app containers, `/Applications`, Downloads and large temporary directories. Check
  the active Codex home and other local profiles such as `~/.codex` and
  `~/.chatgpt-business/codex` for worktrees and app caches. Preserve chats, credentials,
  settings, profiles, local history and offline data.
- Separate rebuildable caches from user data. Check actual locations with tools like
  `uv cache dir` and `npm config get cache`. Prefer native cache commands within
  the selected scope. For closed JetBrains IDEs isolate caches and indexes from
  LocalHistory, plugins and settings. For browsers and Electron apps isolate HTTP
  and code caches from sessions and site storage. Explain rebuild and download costs.
- Review Downloads, Trash, backups, VMs, toolchains, simulators, games and large
  applications separately. Use supported uninstallers only on explicit request.
  Preserve projects and personal files. Leave system data and snapshots under macOS
  management. A temporary path can contain an active build or an entire checkout.

## Docker Desktop

Locate the configured disk image and measure its allocated size with `du -Pk`.
Never delete or truncate the disk. If Docker is stopped, report guest usage as
unknown and leave it stopped for audits. Verify the effective context and endpoint
are local, including environment overrides. Pin the verified context for every call.

- Compare `docker system df -v` with host allocation. Distinguish build cache,
  images, stopped containers and volumes. Check `docker buildx inspect <builder>`
  and every node before measuring with `docker buildx du --builder <builder>`.
  Only prune approved cache on that local builder with `docker buildx prune
  --builder <builder>` and matching filters. Repeat the same measurements.
- For approved images or volumes, inspect exact IDs or names, labels, drivers,
  Compose owners and references from **all** containers, including stopped ones.
  Unused volumes can hold databases or browser state. Explain the risk, respect
  project exclusions and keep uncertain ownership out of bulk selections.
  Recheck identity and references immediately before targeted, non-forced removal.
  Avoid blanket prunes. Preserve other resources and verify survivors afterward.

## Act on the selection

Rank measured groups by potential savings and risk. Keep names stable so "clean
those" selects only the unambiguous prior list. Carry forward exclusions. Ask for
a selection when scope is unclear. Keep Git approvals separate from storage.

Recheck ownership, contents, size and active users (`lsof`, running builds and
recent writes) immediately before removal. Use exact absolute paths under verified
roots. Skip links, mount crossings, changing trees and uncertain targets. Never
clear a whole cache, temp or support tree by name. Get permission before interrupting
active work and restore any apps you closed.

Repeat the same measurements. Report before and after free space, actual change,
estimated bytes removed per group, skipped items and what was preserved. Space in
Trash, Docker or shared APFS blocks may not return to the host immediately.

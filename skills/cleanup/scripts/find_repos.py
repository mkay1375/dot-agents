"""Inventory local project checkouts, grouping linked worktrees by Git common directory."""

import argparse
import json
import os
from pathlib import Path
import stat
import subprocess
import sys


SKIP = {".git", "node_modules", ".venv", "__pycache__"}


def is_link(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def discover(roots):
    repos = {}
    issues = []

    def report(error):
        issues.append(str(error))

    for root in roots:
        try:
            if not root.is_absolute() or ".." in root.parts:
                raise ValueError(f"Expected an absolute project root without '..': {root}")
            for parent in (*reversed(root.parents), root):
                info = parent.lstat()
                if is_link(info) or not stat.S_ISDIR(info.st_mode):
                    raise ValueError(f"Expected a local directory without links: {parent}")
        except (OSError, ValueError) as error:
            report(error)
            continue

        device = info.st_dev
        for folder, dirs, files in os.walk(root, onerror=report):
            path = Path(folder)
            has_marker = ".git" in dirs or ".git" in files
            # os.walk can descend into Windows junctions even with followlinks=False.
            children = []
            for name in dirs:
                if name in SKIP:
                    continue
                try:
                    entry = (path / name).lstat()
                    if is_link(entry):
                        continue
                    if entry.st_dev != device:
                        report(f"Skipped mounted filesystem: {path / name}")
                        continue
                    children.append(name)
                except OSError as error:
                    report(error)
            dirs[:] = children
            if not has_marker:
                continue
            marker = path / ".git"
            try:
                info = marker.lstat()
            except OSError as error:
                report(error)
                continue
            if (is_link(info) or info.st_dev != device
                    or not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode))):
                report(f"Unexpected Git marker: {marker}")
                continue
            result = subprocess.run(
                ["git", "--no-optional-locks", "-C", folder, "rev-parse",
                 "--path-format=absolute", "--show-toplevel", "--git-common-dir",
                 "--show-superproject-working-tree"],
                capture_output=True, encoding="utf-8", errors="surrogateescape",
            )
            fields = result.stdout.splitlines()
            if result.returncode or len(fields) != 2 or Path(fields[0]) != path:
                reason = result.stderr.strip() or "submodule or unexpected checkout"
                report(f"{folder}: {reason}")
                continue
            repos.setdefault(Path(fields[1]), set()).add(path)

    return {
        "repositories": [
            {"common_dir": str(common), "checkouts": sorted(map(str, paths))}
            for common, paths in sorted(repos.items())
        ],
        "issues": issues,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", nargs="+", type=Path)
    inventory = discover(parser.parse_args().roots)
    print(json.dumps(inventory, indent=2))
    sys.exit(1 if inventory["issues"] else 0)

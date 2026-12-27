"""Rank one Mac directory's children by allocated bytes, without following links."""

import argparse
import json
import os
from pathlib import Path
import stat
import sys


def measure(root):
    if not root.is_absolute() or ".." in root.parts:
        raise ValueError("Use an absolute directory path without '..'.")
    for parent in (*reversed(root.parents), root):
        info = parent.lstat()
        if not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"Expected a directory without symlinks at {parent}")

    device = info.st_dev
    seen = set()
    rows = []
    skipped = errors = 0
    for child in sorted(root.iterdir()):
        allocated = 0
        incomplete = False
        pending = [child]
        while pending:
            path = pending.pop()
            try:
                info = os.lstat(path)
                if info.st_dev != device or stat.S_ISLNK(info.st_mode):
                    skipped += 1
                    incomplete = True
                    continue
                if stat.S_ISDIR(info.st_mode):
                    with os.scandir(path) as entries:
                        pending.extend(entry.path for entry in entries)
                elif info.st_nlink > 1:
                    if info.st_ino in seen:
                        continue
                    seen.add(info.st_ino)
                allocated += info.st_blocks * 512
            except OSError as error:
                if errors < 5:
                    print(error, file=sys.stderr)
                errors += 1
                incomplete = True
        rows.append(dict(path=str(child), bytes=allocated, partial=incomplete))

    return {
        "children": sorted(rows, key=lambda row: -row["bytes"]),
        "skipped_links_or_mounts": skipped,
        "read_errors": errors,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--top", type=int, default=15)
    args = parser.parse_args()
    if args.top < 1:
        parser.error("--top must be positive")
    try:
        result = measure(args.root)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    result["children"] = result["children"][:args.top]
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

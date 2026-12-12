"""What a solve changed, counted from its `diff.patch`."""

from pathlib import Path


def count(patch: Path) -> dict:
    files = added = removed = 0
    in_hunk = False
    for line in patch.read_text(errors="replace").splitlines():
        if line.startswith("diff --git "):
            files += 1
            in_hunk = False
        elif line.startswith("@@"):
            in_hunk = True
        elif not in_hunk:
            continue
        elif line.startswith("+"):
            added += 1
        elif line.startswith("-"):
            removed += 1
    return {
        "diff_files": files,
        "diff_added": added,
        "diff_removed": removed,
        "diff_lines": added + removed,
        "diff_bytes": patch.stat().st_size,
    }

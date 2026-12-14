"""Find broken symlinks in the skill folders."""

from __future__ import annotations

from pathlib import Path


def broken_links(project: Path, roots: list[str]) -> list[str]:
    problems: list[str] = []
    for root in roots:
        base = project / root
        if base.is_symlink() and not base.exists():
            problems.append(f"{root} is a broken link to {base.readlink()}")
            continue
        if not base.is_dir():
            continue
        for entry in sorted(base.iterdir()):
            if entry.is_symlink() and not entry.exists():
                problems.append(f"{root}/{entry.name} is a broken link to {entry.readlink()}")
    return problems

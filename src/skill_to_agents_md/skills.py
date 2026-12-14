"""Find SKILL.md folders under the skill roots. Bad frontmatter is reported, never fatal."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

DEFAULT_ROOTS = (".agents/skills", ".github/skills", ".claude/skills")


@dataclass
class Skill:
    name: str
    description: str
    path: str
    folder: Path
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def body(self) -> str:
        text = (self.folder / "SKILL.md").read_text(encoding="utf-8", errors="replace")
        match = re.match(r"^---\r?\n.*?\r?\n---[ \t]*(?:\r?\n|$)", text, re.DOTALL)
        return text[match.end() :] if match else text


@dataclass
class Problem:
    path: str
    message: str


def parse_frontmatter(text: str) -> dict[str, Any]:
    match = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.DOTALL)
    if not match:
        raise ValueError("no frontmatter")
    try:
        data = yaml.safe_load(match.group(1))
    except yaml.YAMLError as exc:
        raise ValueError(f"invalid YAML: {str(exc).splitlines()[0]}") from exc
    if not isinstance(data, dict):
        raise ValueError("frontmatter is not a mapping")
    return data


def display_path(path: Path, project: Path) -> str:
    """A path relative to the project, so the index is the same on every machine."""
    try:
        return Path(os.path.relpath(path, project.resolve())).as_posix()
    except ValueError:  # another drive on Windows
        return path.as_posix()


def find_skills(project: Path, roots: list[str]) -> tuple[list[Skill], list[Problem]]:
    """Find `<root>/<name>/SKILL.md`. The same folder reached by two roots is listed once."""
    skills: list[Skill] = []
    problems: list[Problem] = []
    seen: set[Path] = set()
    for root in roots:
        base = (project / root).resolve() if not Path(root).is_absolute() else Path(root)
        if not base.is_dir():
            continue
        for folder in sorted(p for p in base.iterdir() if p.is_dir()):
            skill_md = folder / "SKILL.md"
            real = folder.resolve()
            if not skill_md.is_file() or real in seen:
                continue
            seen.add(real)
            shown = display_path(skill_md, project)
            try:
                meta = parse_frontmatter(skill_md.read_text(encoding="utf-8", errors="replace"))
            except ValueError as exc:
                problems.append(Problem(shown, str(exc)))
                continue
            name = meta.get("name")
            description = meta.get("description")
            if not isinstance(name, str) or not name.strip():
                problems.append(Problem(shown, "missing name"))
                continue
            if not isinstance(description, str) or not description.strip():
                problems.append(Problem(shown, "missing description"))
                continue
            skills.append(Skill(name.strip(), " ".join(description.split()), shown, folder, meta))
    return skills, problems

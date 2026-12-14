"""Choose which skills belong in the index for this project."""

from __future__ import annotations

from collections.abc import Sequence
from fnmatch import fnmatchcase
from typing import Any

from .detect import SUFFIXES, Detection, norm_py
from .skills import Skill


def language_of(name: str) -> str | None:
    """The language a skill name ends with (`-py`, `-ts`, `-dotnet`, `-java`, `-rust`), if any."""
    for suffix, language in SUFFIXES.items():
        if name.lower().endswith(f"-{suffix}"):
            return language
    return None


def declared_packages(meta: dict[str, Any]) -> set[str]:
    metadata = meta.get("metadata")
    raw = metadata.get("packages") if isinstance(metadata, dict) else None
    if isinstance(raw, str):
        raw = [p for p in raw.replace(",", " ").split() if p]
    if not isinstance(raw, list):
        return set()
    return {str(p).strip() for p in raw if str(p).strip()}


def _matches(skill: Skill, patterns: Sequence[str]) -> bool:
    return any(fnmatchcase(skill.name, p) or fnmatchcase(skill.path, p) for p in patterns)


def relevant(skill: Skill, detection: Detection) -> bool:
    """A skill with no language suffix and no packages cannot be judged, so it stays."""
    language = language_of(skill.name)
    packages = declared_packages(skill.meta)
    if language is None and not packages:
        return True
    if language is not None and language in detection.languages:
        return True
    known = {norm_py(p) for p in detection.all_packages} | detection.all_packages
    return any(p in known or norm_py(p) in known for p in packages)


def select_skills(
    skills: list[Skill],
    detection: Detection | None,
    include: Sequence[str] = (),
    exclude: Sequence[str] = (),
) -> list[Skill]:
    chosen = []
    for skill in skills:
        if _matches(skill, exclude):
            continue
        keep = True
        if detection is not None:
            keep = relevant(skill, detection) or _matches(skill, include)
        elif include:
            keep = _matches(skill, include)
        if keep:
            chosen.append(skill)
    return sorted(chosen, key=lambda s: (s.name.lower(), s.path))

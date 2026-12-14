from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path

import pytest

FIXTURES = Path(__file__).resolve().parent / "fixtures"
ProjectFactory = Callable[[str], Path]


@pytest.fixture
def project(tmp_path: Path) -> ProjectFactory:
    """Copy a fixture project into a temp folder so tests can write to it."""

    def make(name: str) -> Path:
        target = tmp_path / name
        shutil.copytree(FIXTURES / name, target, symlinks=True)
        return target

    return make


def write_skill(root: Path, name: str, description: str = "Does a thing.", extra: str = "") -> Path:
    folder = root / name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {description}\n{extra}---\n# {name}\n"
    )
    return folder

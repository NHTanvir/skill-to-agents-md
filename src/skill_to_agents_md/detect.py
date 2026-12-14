"""Read the project's manifests to learn its languages and direct packages."""

from __future__ import annotations

import json
import re
import tomllib
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

SKIP = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "target",
    "bin",
    "obj",
    "dist",
    "build",
    "__pycache__",
}
MAX_DEPTH = 3
SUFFIXES = {"py": "py", "ts": "ts", "dotnet": "dotnet", "java": "java", "rust": "rust"}


@dataclass
class Detection:
    languages: set[str] = field(default_factory=set)
    packages: dict[str, set[str]] = field(default_factory=dict)
    manifests: list[Path] = field(default_factory=list)

    def add(self, language: str, names: set[str], manifest: Path) -> None:
        self.languages.add(language)
        self.packages.setdefault(language, set()).update(names)
        self.manifests.append(manifest)

    @property
    def all_packages(self) -> set[str]:
        return set().union(*self.packages.values()) if self.packages else set()


def norm_py(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _py_requirement(spec: str) -> str | None:
    match = re.match(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)", spec)
    return norm_py(match.group(1)) if match else None


def read_pyproject(path: Path) -> set[str]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    project = data.get("project", {})
    for spec in project.get("dependencies", []):
        if name := _py_requirement(spec):
            names.add(name)
    for specs in project.get("optional-dependencies", {}).values():
        names.update(n for s in specs if (n := _py_requirement(s)))
    for group in data.get("dependency-groups", {}).values():
        names.update(n for s in group if isinstance(s, str) and (n := _py_requirement(s)))
    poetry = data.get("tool", {}).get("poetry", {})
    names.update(norm_py(k) for k in poetry.get("dependencies", {}) if k.lower() != "python")
    for group in poetry.get("group", {}).values():
        names.update(norm_py(k) for k in group.get("dependencies", {}))
    return names


def read_requirements(path: Path) -> set[str]:
    names: set[str] = set()
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.split("#")[0].strip()
        if line and not line.startswith(("-", "git+", "http")):
            if name := _py_requirement(line):
                names.add(name)
    return names


def read_package_json(path: Path) -> set[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for key in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        names.update(data.get(key, {}))
    return names


def read_csproj(path: Path) -> dict[str, str | None]:
    root = ET.fromstring(path.read_text(encoding="utf-8-sig"))
    found: dict[str, str | None] = {}
    for element in root.iter():
        if element.tag.split("}")[-1] != "PackageReference":
            continue
        name = element.get("Include") or element.get("Update")
        if not name:
            continue
        version = element.get("Version")
        if version is None:
            child = next((c for c in element if c.tag.split("}")[-1] == "Version"), None)
            version = child.text.strip() if child is not None and child.text else None
        found[name] = version
    return found


def read_pom(path: Path) -> set[str]:
    root = ET.fromstring(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for dependency in root.iter():
        if dependency.tag.split("}")[-1] != "dependency":
            continue
        values = {c.tag.split("}")[-1]: (c.text or "").strip() for c in dependency}
        if values.get("artifactId"):
            names.add(values["artifactId"])
            if values.get("groupId"):
                names.add(f"{values['groupId']}:{values['artifactId']}")
    return names


def read_cargo(path: Path) -> set[str]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for table in ("dependencies", "dev-dependencies", "build-dependencies"):
        names.update(data.get(table, {}))
    return names


def _manifests(project: Path) -> list[Path]:
    found: list[Path] = []

    def walk(folder: Path, depth: int) -> None:
        for entry in sorted(folder.iterdir()):
            if entry.is_dir() and not entry.is_symlink():
                if entry.name not in SKIP and depth < MAX_DEPTH:
                    walk(entry, depth + 1)
            elif entry.is_file() and (
                entry.name in ("pyproject.toml", "package.json", "pom.xml", "Cargo.toml")
                or entry.suffix == ".csproj"
                or re.fullmatch(r"requirements[^/]*\.txt", entry.name)
            ):
                found.append(entry)

    walk(project, 0)
    return found


def detect(project: Path) -> Detection:
    result = Detection()
    for path in _manifests(project):
        try:
            if path.name == "pyproject.toml":
                result.add("py", read_pyproject(path), path)
            elif path.name.startswith("requirements"):
                result.add("py", read_requirements(path), path)
            elif path.name == "package.json":
                result.add("ts", read_package_json(path), path)
            elif path.suffix == ".csproj":
                result.add("dotnet", set(read_csproj(path)), path)
            elif path.name == "pom.xml":
                result.add("java", read_pom(path), path)
            elif path.name == "Cargo.toml":
                result.add("rust", read_cargo(path), path)
        except (OSError, ValueError, ET.ParseError, tomllib.TOMLDecodeError):
            continue
    return result

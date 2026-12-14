"""Resolved versions of the project's direct dependencies, read from lockfiles and project files."""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass
from pathlib import Path

from .detect import Detection, norm_py, read_csproj


@dataclass(frozen=True)
class Version:
    name: str
    version: str
    source: str


def _toml_packages(path: Path) -> dict[str, str]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return {
        str(p["name"]): str(p["version"])
        for p in data.get("package", [])
        if "name" in p and "version" in p
    }


def _npm_packages(path: Path) -> dict[str, str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    for key, value in data.get("packages", {}).items():
        if (
            key.startswith("node_modules/")
            and key.count("node_modules/") == 1
            and "version" in value
        ):
            out[key[len("node_modules/") :]] = value["version"]
    for key, value in data.get("dependencies", {}).items():
        out.setdefault(key, value.get("version", ""))
    return out


def resolve_versions(project: Path, detection: Detection) -> list[Version]:
    """Direct dependencies only. Each lockfile is read from the folder of its manifest."""
    found: dict[tuple[str, str], Version] = {}

    def add(name: str, version: str, source: Path) -> None:
        if version:
            shown = (
                source.relative_to(project).as_posix()
                if source.is_relative_to(project)
                else source.as_posix()
            )
            found.setdefault((name, shown), Version(name, version, shown))

    for manifest in detection.manifests:
        folder = manifest.parent
        try:
            if manifest.name in ("pyproject.toml",) or manifest.name.startswith("requirements"):
                direct = detection.packages.get("py", set())
                for lock in ("uv.lock", "poetry.lock"):
                    if (folder / lock).is_file():
                        for name, version in _toml_packages(folder / lock).items():
                            if norm_py(name) in direct:
                                add(norm_py(name), version, folder / lock)
                        break
            elif manifest.name == "package.json" and (folder / "package-lock.json").is_file():
                direct = detection.packages.get("ts", set())
                for name, version in _npm_packages(folder / "package-lock.json").items():
                    if name in direct:
                        add(name, version, folder / "package-lock.json")
            elif manifest.name == "Cargo.toml" and (folder / "Cargo.lock").is_file():
                direct = detection.packages.get("rust", set())
                for name, version in _toml_packages(folder / "Cargo.lock").items():
                    if name in direct:
                        add(name, version, folder / "Cargo.lock")
            elif manifest.suffix == ".csproj":
                for package, declared in read_csproj(manifest).items():
                    if declared:
                        add(package, declared, manifest)
        except (OSError, ValueError, tomllib.TOMLDecodeError):
            continue
    return sorted(found.values(), key=lambda v: (v.name.lower(), v.source))

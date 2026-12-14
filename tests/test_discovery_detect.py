from __future__ import annotations

import os
from pathlib import Path

import pytest

from skill_to_agents_md.detect import detect, norm_py, read_csproj, read_pom, read_requirements
from skill_to_agents_md.links import broken_links
from skill_to_agents_md.skills import find_skills, parse_frontmatter
from skill_to_agents_md.versions import resolve_versions
from tests.conftest import ProjectFactory, write_skill


def test_discovers_skills_in_all_roots(tmp_path: Path) -> None:
    for root in (".agents/skills", ".github/skills", ".claude/skills"):
        write_skill(tmp_path / root, f"skill-{root.split('/')[0].strip('.')}")
    skills, problems = find_skills(tmp_path, [".agents/skills", ".github/skills", ".claude/skills"])
    assert [s.name for s in skills] == ["skill-agents", "skill-github", "skill-claude"]
    assert problems == []
    assert skills[0].path == ".agents/skills/skill-agents/SKILL.md"


def test_the_same_folder_reached_through_two_roots_is_listed_once(tmp_path: Path) -> None:
    write_skill(tmp_path / ".github/skills", "shared")
    (tmp_path / ".claude").mkdir()
    os.symlink("../.github/skills", tmp_path / ".claude/skills")
    skills, _ = find_skills(tmp_path, [".github/skills", ".claude/skills"])
    assert [s.name for s in skills] == ["shared"]


def test_bad_frontmatter_reported_not_fatal(tmp_path: Path) -> None:
    root = tmp_path / ".agents/skills"
    write_skill(root, "good")
    (root / "no-fm").mkdir()
    (root / "no-fm/SKILL.md").write_text("# nothing")
    (root / "bad-yaml").mkdir()
    (root / "bad-yaml/SKILL.md").write_text("---\nname: [oops\n---\n")
    (root / "no-desc").mkdir()
    (root / "no-desc/SKILL.md").write_text("---\nname: no-desc\n---\n")
    (root / "no-name").mkdir()
    (root / "no-name/SKILL.md").write_text("---\ndescription: x\n---\n")
    (root / "empty-folder").mkdir()
    skills, problems = find_skills(tmp_path, [".agents/skills"])
    assert [s.name for s in skills] == ["good"]
    assert {p.path.split("/")[-2]: p.message for p in problems} == {
        "no-fm": "no frontmatter",
        "bad-yaml": "invalid YAML: while parsing a flow sequence",
        "no-desc": "missing description",
        "no-name": "missing name",
    }


def test_descriptions_are_collapsed_to_one_line(tmp_path: Path) -> None:
    write_skill(tmp_path / ".agents/skills", "x", "line one\n  line two")
    skills, _ = find_skills(tmp_path, [".agents/skills"])
    assert skills[0].description == "line one line two"
    assert "Body" not in skills[0].body and "# x" in skills[0].body


def test_parse_frontmatter_errors() -> None:
    with pytest.raises(ValueError, match="frontmatter is not a mapping"):
        parse_frontmatter("---\n- a\n---\n")


def test_detect_pyproject_and_requirements(project: ProjectFactory) -> None:
    py = detect(project("py-app"))
    assert py.languages == {"py"}
    assert py.packages["py"] == {"azure-cosmos", "azure-identity", "requests", "pytest"}
    mixed = detect(project("mixed"))
    assert mixed.languages == {"py", "ts", "rust", "java"}
    assert mixed.packages["py"] == {"flask", "requests"}
    assert "serde" in mixed.packages["rust"] and "tempfile" in mixed.packages["rust"]
    assert "should-not-be-read" not in mixed.packages["ts"]
    assert (
        "org.springframework:spring-core" in mixed.packages["java"]
        and "spring-core" in mixed.packages["java"]
    )


def test_detect_csproj_package_reference(project: ProjectFactory) -> None:
    found = detect(project("dotnet-app"))
    assert found.languages == {"dotnet"}
    assert found.packages["dotnet"] == {"Azure.Storage.Blobs", "Newtonsoft.Json", "NoVersion"}
    assert read_csproj(next(p for p in found.manifests if p.suffix == ".csproj")) == {
        "Azure.Storage.Blobs": "12.19.1",
        "Newtonsoft.Json": "13.0.3",
        "NoVersion": None,
    }


def test_detect_ts_and_unreadable_manifests(project: ProjectFactory, tmp_path: Path) -> None:
    assert detect(project("ts-app")).packages["ts"] == {"zod", "@azure/cosmos", "typescript"}
    broken = tmp_path / "broken"
    broken.mkdir()
    (broken / "package.json").write_text("{not json")
    (broken / "pyproject.toml").write_text("[[[")
    assert detect(broken).languages == set()
    assert norm_py("Azure_Identity.Core") == "azure-identity-core"


def test_requirements_and_pom_readers(tmp_path: Path) -> None:
    req = tmp_path / "requirements-dev.txt"
    req.write_text("# c\nflask==3\n-r base.txt\ngit+https://x/y\nRequests>=2 # inline\n\n")
    assert read_requirements(req) == {"flask", "requests"}
    pom = tmp_path / "pom.xml"
    pom.write_text(
        "<project><dependencies><dependency><artifactId>a</artifactId></dependency></dependencies></project>"
    )
    assert read_pom(pom) == {"a"}


def test_versions_from_uv_lock_and_package_lock(project: ProjectFactory) -> None:
    py_root = project("py-app")
    versions = {v.name: (v.version, v.source) for v in resolve_versions(py_root, detect(py_root))}
    assert versions["azure-cosmos"] == ("4.9.0", "uv.lock")
    assert versions["azure-identity"][0] == "1.19.0"
    assert "urllib3" not in versions
    ts_root = project("ts-app")
    ts = {v.name: v.version for v in resolve_versions(ts_root, detect(ts_root))}
    assert ts == {"@azure/cosmos": "4.2.0", "typescript": "5.6.3", "zod": "3.23.8"}


def test_versions_from_cargo_lock_and_csproj(project: ProjectFactory) -> None:
    mixed = project("mixed")
    cargo = {
        v.name: v.version
        for v in resolve_versions(mixed, detect(mixed))
        if v.source.endswith("Cargo.lock")
    }
    assert cargo == {"serde": "1.0.210", "tempfile": "3.12.0"}
    dotnet = project("dotnet-app")
    versions = {v.name: v.version for v in resolve_versions(dotnet, detect(dotnet))}
    assert versions == {"Azure.Storage.Blobs": "12.19.1", "Newtonsoft.Json": "13.0.3"}


def test_broken_symlink_reported(tmp_path: Path) -> None:
    write_skill(tmp_path / ".github/skills", "ok")
    os.symlink("../nowhere", tmp_path / ".github/skills/dangling")
    (tmp_path / ".claude").mkdir()
    os.symlink("../.github/missing", tmp_path / ".claude/skills")
    messages = broken_links(tmp_path, [".github/skills", ".claude/skills", ".agents/skills"])
    assert messages == [
        ".github/skills/dangling is a broken link to ../nowhere",
        ".claude/skills is a broken link to ../.github/missing",
    ]
    assert broken_links(tmp_path, [".agents/skills"]) == []


def test_a_root_outside_the_project_gets_a_relative_path(tmp_path: Path) -> None:
    project = tmp_path / "app"
    project.mkdir()
    write_skill(tmp_path / "shared" / "skills", "outside")
    skills, _ = find_skills(project, [str(tmp_path / "shared" / "skills")])
    assert skills[0].path == "../shared/skills/outside/SKILL.md"
    assert str(tmp_path) not in skills[0].path

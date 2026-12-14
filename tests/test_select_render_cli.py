from __future__ import annotations

import os
from pathlib import Path

import pytest

from skill_to_agents_md import block
from skill_to_agents_md.cli import main
from skill_to_agents_md.detect import Detection, detect
from skill_to_agents_md.render import END, START, estimate_tokens, render_block
from skill_to_agents_md.select import declared_packages, language_of, select_skills
from skill_to_agents_md.skills import find_skills
from tests.conftest import ProjectFactory, write_skill


def names(
    project: Path, roots: list[str], detection: Detection | None, **kwargs: list[str]
) -> list[str]:
    skills, _ = find_skills(project, roots)
    return [s.name for s in select_skills(skills, detection, **kwargs)]


def test_suffix_filter_keeps_py_drops_dotnet(project: ProjectFactory) -> None:
    root = project("py-app")
    kept = names(root, [".github/skills"], detect(root))
    assert "azure-cosmos-db-py" in kept
    assert "azure-storage-blob-ts" not in kept and "azure-identity-dotnet" not in kept
    assert "code-review" in kept
    assert names(root, [".github/skills"], None) == sorted(
        [
            "azure-cosmos-db-py",
            "azure-storage-blob-ts",
            "azure-identity-dotnet",
            "code-review",
            "needs-packages",
            "needs-other",
        ]
    )


def test_metadata_packages_match(project: ProjectFactory) -> None:
    root = project("py-app")
    kept = names(root, [".github/skills"], detect(root))
    assert "needs-packages" in kept and "needs-other" not in kept
    assert declared_packages({"metadata": {"packages": "a, b c"}}) == {"a", "b", "c"}
    assert declared_packages({"metadata": {"packages": ["x"]}}) == {"x"}
    assert declared_packages({"metadata": "no"}) == set() and declared_packages({}) == set()


def test_language_suffixes() -> None:
    assert [
        language_of(n)
        for n in ("a-py", "a-TS", "a-dotnet", "a-java", "a-rust", "python-helper", "a-go")
    ] == [
        "py",
        "ts",
        "dotnet",
        "java",
        "rust",
        None,
        None,
    ]


def test_include_exclude_globs(project: ProjectFactory) -> None:
    root = project("py-app")
    found = detect(root)
    assert "azure-storage-blob-ts" in names(
        root, [".github/skills"], found, include=["azure-storage-*"]
    )
    assert "code-review" not in names(root, [".github/skills"], found, exclude=["code-*"])
    assert "azure-storage-blob-ts" not in names(
        root, [".github/skills"], found, include=["azure-*"], exclude=["*-ts"]
    )
    assert names(root, [".github/skills"], None, include=["azure-cosmos*"]) == [
        "azure-cosmos-db-py"
    ]
    assert names(root, [".github/skills"], None, exclude=["needs-*"]) == sorted(
        ["azure-cosmos-db-py", "azure-storage-blob-ts", "azure-identity-dotnet", "code-review"]
    )


def test_mixed_project_keeps_every_detected_language(project: ProjectFactory) -> None:
    root = project("mixed")
    assert names(root, [".agents/skills"], detect(root)) == [
        "flask-py",
        "react-ts",
        "serde-rust",
        "spring-java",
    ]


def test_render_block_table_versions_and_inline(project: ProjectFactory) -> None:
    root = project("py-app")
    skills, _ = find_skills(root, [".github/skills"])
    chosen = [s for s in skills if s.name == "azure-cosmos-db-py"]
    rendered = render_block(chosen, [], ["azure-cosmos-db-py"])
    assert rendered.text.startswith(START) and rendered.text.endswith(END)
    assert (
        "| azure-cosmos-db-py | Working with Cosmos DB from Python | .github/skills/azure-cosmos-db-py/SKILL.md |"
        in rendered.text
    )
    assert (
        "### azure-cosmos-db-py" in rendered.text and "Body of azure-cosmos-db-py." in rendered.text
    )
    assert "## Project versions" not in rendered.text
    assert estimate_tokens("a" * 9) == 3 and rendered.tokens == estimate_tokens(rendered.text)
    assert "No skills matched" in render_block([], []).text


def test_pipes_in_descriptions_are_escaped(tmp_path: Path) -> None:
    write_skill(tmp_path / ".agents/skills", "x", "use a | b")
    skills, _ = find_skills(tmp_path, [".agents/skills"])
    assert "use a \\| b" in render_block(skills, []).text


def test_block_upsert_idempotent_keeps_human_text() -> None:
    human = "# My project\n\nKeep this.\n\n## Notes\n\n- also keep\n"
    first = block.upsert(human, f"{START}\none\n{END}")
    assert first.startswith(human.rstrip())
    assert block.upsert(first, f"{START}\none\n{END}") == first
    second = block.upsert(first, f"{START}\ntwo\n{END}")
    assert "two" in second and "one" not in second and second.count(START) == 1
    assert second.startswith(human.rstrip()) and "- also keep" in second
    assert block.upsert("", f"{START}\nx\n{END}") == f"{START}\nx\n{END}\n"


def test_crlf_is_kept() -> None:
    crlf = "# Title\r\n\r\nText.\r\n"
    out = block.upsert(crlf, f"{START}\nrow\n{END}")
    assert out.replace("\r\n", "").count("\n") == 0
    assert block.upsert(out, f"{START}\nrow\n{END}") == out
    assert block.is_current(out, f"{START}\nrow\n{END}")


def run(project: Path, *args: str) -> int:
    return main(["generate", "--project", str(project), *args])


def test_generate_writes_and_check_exits_1_on_drift(
    project: ProjectFactory, capsys: pytest.CaptureFixture[str]
) -> None:
    root = project("py-app")
    assert run(root, "--check") == 1
    assert run(root, "--detect") == 0
    text = (root / "AGENTS.md").read_text()
    assert "azure-cosmos-db-py" in text and "azure-storage-blob-ts" not in text
    assert (
        "- azure-cosmos 4.9.0 (uv.lock)" in text
        and "- requests 2.32.3 (uv.lock)" in text
        and "urllib3" not in text
    )
    assert run(root, "--detect", "--check") == 0
    assert "up to date" in capsys.readouterr().out
    write_skill(root / ".github/skills", "brand-new-py")
    assert run(root, "--detect", "--check") == 1
    assert run(root, "--detect") == 0 and run(root, "--detect", "--check") == 0
    before = (root / "AGENTS.md").read_text()
    assert run(root, "--detect") == 0
    assert (root / "AGENTS.md").read_text() == before
    assert "already up to date" in capsys.readouterr().out


def test_generate_keeps_text_outside_the_markers(project: ProjectFactory) -> None:
    root = project("py-app")
    (root / "AGENTS.md").write_text("# Human notes\n\nBuild with make.\n")
    run(root, "--detect")
    run(root, "--detect", "--exclude", "code-review")
    text = (root / "AGENTS.md").read_text()
    assert text.startswith("# Human notes\n\nBuild with make.") and "code-review" not in text
    assert text.count("<!-- skills-index:start -->") == 1


def test_budget_exceeded_exits_1_and_writes_nothing(
    project: ProjectFactory, capsys: pytest.CaptureFixture[str]
) -> None:
    root = project("py-app")
    assert run(root, "--budget", "5") == 1
    assert "the budget is 5" in capsys.readouterr().err
    assert not (root / "AGENTS.md").exists()
    assert run(root, "--budget", "100000") == 0
    assert run(root, "--inline", "code-review", "--budget", "20") == 1


def test_out_file_and_inline(project: ProjectFactory) -> None:
    root = project("py-app")
    out = root / "docs" / "SKILLS.md"
    out.parent.mkdir()
    assert run(root, "--out", str(out), "--inline", "code-review") == 0
    assert "### code-review" in out.read_text() and not (root / "AGENTS.md").exists()


def test_no_skills_is_an_error_and_bad_frontmatter_is_a_warning(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(tmp_path) == 1
    assert "no skills found" in capsys.readouterr().err
    bad = tmp_path / ".agents/skills/bad"
    bad.mkdir(parents=True)
    (bad / "SKILL.md").write_text("no frontmatter")
    write_skill(tmp_path / ".agents/skills", "good")
    assert run(tmp_path) == 0
    assert "warning: .agents/skills/bad/SKILL.md: no frontmatter" in capsys.readouterr().err


def test_links_command_exit_codes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_skill(tmp_path / ".github/skills", "ok")
    assert main(["links", "--project", str(tmp_path)]) == 0
    assert "no broken links" in capsys.readouterr().out
    os.symlink("../gone", tmp_path / ".github/skills/dangling")
    assert main(["links", "--project", str(tmp_path)]) == 1
    assert "dangling is a broken link" in capsys.readouterr().out

"""Render the skills index block and measure its size."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .skills import Skill
from .versions import Version

START = "<!-- skills-index:start -->"
END = "<!-- skills-index:end -->"


def estimate_tokens(text: str) -> int:
    """A rough count: characters divided by four, rounded up."""
    return -(-len(text) // 4)


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


@dataclass
class Rendered:
    text: str
    chars: int
    tokens: int


def render_block(
    skills: Sequence[Skill], versions: Sequence[Version], inline: Sequence[str] = ()
) -> Rendered:
    lines = [START, "## Skills (read the file before working in that area)", ""]
    if skills:
        lines += ["| Skill | Use when | File |", "|---|---|---|"]
        lines += [f"| {_cell(s.name)} | {_cell(s.description)} | {_cell(s.path)} |" for s in skills]
    else:
        lines.append("No skills matched this project.")
    wanted = {name.lower() for name in inline}
    for skill in skills:
        if skill.name.lower() in wanted:
            lines += ["", f"### {skill.name}", "", skill.body.strip()]
    if versions:
        lines += ["", "## Project versions", ""]
        lines += [f"- {v.name} {v.version} ({v.source})" for v in versions]
    lines.append(END)
    text = "\n".join(lines)
    return Rendered(text, len(text), estimate_tokens(text))

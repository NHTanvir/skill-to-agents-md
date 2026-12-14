"""Write the index between markers in AGENTS.md without touching anything else."""

from __future__ import annotations

from .render import END, START


def eol_of(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def _range(text: str) -> tuple[int, int] | None:
    start = text.find(START)
    if start == -1:
        return None
    end = text.find(END, start)
    return None if end == -1 else (start, end + len(END))


def upsert(text: str, block: str) -> str:
    """Replace the marked block, or append it. Re-running with the same block changes nothing."""
    eol = "\n" if text == "" else eol_of(text)
    body = block.replace("\n", eol)
    found = _range(text)
    if found:
        return text[: found[0]] + body + text[found[1] :]
    if not text.strip():
        return body + eol
    return text.rstrip("\r\n") + eol + eol + body + eol


def is_current(text: str, block: str) -> bool:
    """True when the file already holds exactly this block."""
    return upsert(text, block) == text and _range(text) is not None

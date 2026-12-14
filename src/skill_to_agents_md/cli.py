"""Command line: generate the AGENTS.md skills index, or find broken skill links."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from . import block
from .detect import Detection, detect
from .links import broken_links
from .render import render_block
from .select import select_skills
from .skills import DEFAULT_ROOTS, find_skills
from .versions import resolve_versions


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="skill-to-agents-md", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p: argparse.ArgumentParser) -> None:
        p.add_argument(
            "--project", type=Path, default=Path("."), help="project folder (default: .)"
        )
        p.add_argument(
            "--root", action="append", default=[], help="skill folder to scan; repeatable"
        )

    gen = sub.add_parser("generate", help="write or check the skills index block")
    common(gen)
    gen.add_argument(
        "--detect", action="store_true", help="keep only skills that match this project"
    )
    gen.add_argument(
        "--include", action="append", default=[], metavar="GLOB", help="always keep matching skills"
    )
    gen.add_argument(
        "--exclude", action="append", default=[], metavar="GLOB", help="drop matching skills"
    )
    gen.add_argument(
        "--inline", action="append", default=[], metavar="NAME", help="embed this skill's body"
    )
    gen.add_argument(
        "--budget", type=int, metavar="TOKENS", help="fail if the block is larger (chars / 4)"
    )
    gen.add_argument("--out", type=Path, help="file to write (default: AGENTS.md in the project)")
    gen.add_argument(
        "--check", action="store_true", help="write nothing; exit 1 if the file is out of date"
    )

    links = sub.add_parser("links", help="report broken symlinks in the skill folders")
    common(links)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    project = args.project.resolve()
    roots = args.root or list(DEFAULT_ROOTS)
    if args.command == "links":
        problems = broken_links(project, roots)
        for problem in problems:
            print(problem)
        if not problems:
            print("no broken links")
        return 1 if problems else 0
    return _generate(args, project, roots)


def _generate(args: argparse.Namespace, project: Path, roots: list[str]) -> int:
    skills, problems = find_skills(project, roots)
    for problem in problems:
        print(f"warning: {problem.path}: {problem.message}", file=sys.stderr)
    if not skills and not problems:
        print(f"error: no skills found in {', '.join(roots)} (use --root)", file=sys.stderr)
        return 1
    detection: Detection | None = detect(project) if args.detect else None
    chosen = select_skills(skills, detection, args.include, args.exclude)
    versions = resolve_versions(project, detection) if detection is not None else []
    rendered = render_block(chosen, versions, args.inline)
    print(
        f"{len(chosen)} of {len(skills)} skills, block {rendered.chars} chars (~{rendered.tokens} tokens)"
    )
    if args.budget is not None and rendered.tokens > args.budget:
        print(
            f"error: the block is ~{rendered.tokens} tokens; the budget is {args.budget}",
            file=sys.stderr,
        )
        return 1
    out = args.out or project / "AGENTS.md"
    current = out.read_text(encoding="utf-8") if out.exists() else ""
    if args.check:
        if block.is_current(current, rendered.text):
            print(f"{out.name} is up to date")
            return 0
        print(
            f"error: {out.name} is out of date; run: skill-to-agents-md generate", file=sys.stderr
        )
        return 1
    updated = block.upsert(current, rendered.text)
    if updated != current:
        out.write_text(updated, encoding="utf-8", newline="")
        print(f"wrote {out}")
    else:
        print(f"{out.name} already up to date")
    return 0

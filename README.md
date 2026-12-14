# skill-to-agents-md — convert agent skills (SKILL.md) into a project-filtered AGENTS.md index

Turn a folder of skills into a short `AGENTS.md` index that only lists what this project uses, with the SDK versions it really has.

```bash
uvx skill-to-agents-md generate --detect
```

This writes a block between markers in `AGENTS.md`:

```markdown
<!-- skills-index:start -->
## Skills (read the file before working in that area)

| Skill | Use when | File |
|---|---|---|
| azure-cosmos-db-py | Working with Cosmos DB from Python | .github/skills/azure-cosmos-db-py/SKILL.md |

## Project versions

- azure-cosmos 4.9.0 (uv.lock)
<!-- skills-index:end -->
```

An agent that reads `AGENTS.md` sees one row per skill and opens a `SKILL.md` only when its description matches the task. That is the progressive disclosure that native skill support gives, without symlinks or format translation. Text outside the markers is never touched, and CRLF line endings are kept.

## Options

| Option | Effect |
|---|---|
| `--detect` | keep only skills that match the project (see below) and add a Project versions list |
| `--include GLOB` | always keep matching skills, even when `--detect` would drop them |
| `--exclude GLOB` | drop matching skills (wins over `--include`) |
| `--inline NAME` | put that skill's full body in the block |
| `--budget TOKENS` | exit 1 and write nothing if the block is larger (characters divided by four) |
| `--check` | write nothing; exit 1 if the file is out of date, for CI |
| `--out FILE` | write the block to another file |
| `--root DIR` | skill folder to scan; repeatable. Default: `.agents/skills`, `.github/skills`, `.claude/skills` |
| `--project DIR` | project folder (default: the current folder) |

The command always prints the block size, for example `52 of 61 skills, block 27795 chars (~6949 tokens)`. A skill with broken frontmatter is reported as a warning and skipped; it does not stop the run. `skill-to-agents-md links` lists broken symlinks in the skill folders and exits 1 if there are any.

## How `--detect` chooses

It reads the project's manifests (`pyproject.toml`, `requirements*.txt`, `package.json`, `*.csproj`, `pom.xml`, `Cargo.toml`, up to three folders deep, skipping `node_modules`, virtual environments and build folders) and keeps a skill when:

- its name ends in `-py`, `-ts`, `-dotnet`, `-java` or `-rust` and that language is in the project, or
- its frontmatter `metadata.packages` names a package the project depends on, or
- it names no language and no package at all, so there is nothing to filter on.

## Real versions

Under Project versions it lists the resolved version of each **direct** dependency, read from `uv.lock`, `poetry.lock`, `package-lock.json`, `Cargo.lock` and the `PackageReference` entries of `*.csproj` files. Transitive dependencies are left out. The point is to tell the agent which SDK versions are installed, so it does not write code for newer APIs.

## Keep it in sync

```bash
uvx skill-to-agents-md generate --detect --check   # in CI: fails when skills changed but AGENTS.md did not
uvx skill-to-agents-md generate --detect           # regenerate
```

## For coding agents

```
Before using an SDK, read the "Skills" block in AGENTS.md and open the listed SKILL.md that matches the task.
Use the versions under "Project versions"; do not use APIs newer than those.
After adding or removing skills run: uvx skill-to-agents-md generate --detect
```

## Docs

- [How do I use SKILL.md skills with an agent that only reads AGENTS.md?](docs/agents-md-only-agents.md)
- [How many skills should I load before context rot?](docs/how-many-skills.md)
- [Broken symlinks for skills: how do I share skills without symlinks?](docs/without-symlinks.md)
- [How do I tell a coding agent which SDK versions my project uses?](docs/sdk-versions.md)
- [How do I keep AGENTS.md in sync with my skills folder?](docs/keep-in-sync.md)
- [skill-to-agents-md vs microsoft/skills](docs/vs-microsoft-skills.md)

## What this is not

It contains no skill content, custom agents, plugins or MCP configs. It does not summarise skills with a model: descriptions are used as written. It does not fetch or install skills. It resolves direct dependencies only. It writes one block, not per-agent rule formats such as `.mdc`; use `--out` to put the same block anywhere. No watch mode or editor extension.

## Development

```bash
uv sync
uv run ruff check . && uv run mypy && uv run pytest
```

MIT licensed.

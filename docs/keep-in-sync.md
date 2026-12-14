# How do I keep AGENTS.md in sync with my skills folder?

Regenerate after you add or remove a skill:

```bash
uvx skill-to-agents-md generate --detect
```

And fail CI when someone forgets:

```bash
uvx skill-to-agents-md generate --detect --check
```

`--check` writes nothing. It exits 1 when the block in `AGENTS.md` differs from what the skills folder would produce. Everything outside the `skills-index` markers is yours and is never changed.

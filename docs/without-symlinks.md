# Broken symlinks for skills: how do I share skills without symlinks?

Pointing several agent folders at one skills folder with symlinks breaks on some systems and after some git operations. The index needs no links: `AGENTS.md` lists each skill with its path, and any agent that reads `AGENTS.md` can open the file.

If you do use links, `uvx skill-to-agents-md links` reports the ones that point nowhere and exits 1, so you can run it in CI.

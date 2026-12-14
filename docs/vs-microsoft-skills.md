# skill-to-agents-md vs microsoft/skills

[microsoft/skills](https://github.com/microsoft/skills) is a collection of skills, custom agents and an `AGENTS.md` template for Azure SDKs and Microsoft Foundry. This tool provides none of that content. It builds an index for any skill pack, so the two work together.

| | skill-to-agents-md | microsoft/skills |
|---|---|---|
| What it is | An index generator | Skill content, agents and a template |
| Works with | Any pack: microsoft/skills, anthropics/skills, your own | Azure and Foundry skills |
| Choosing skills | `--detect` from your manifests | A manual wizard |
| `AGENTS.md` | Generated from the skills you have, with versions | A static template |
| Sharing across agents | A table any `AGENTS.md` reader can use | Symlinks |

Install microsoft/skills for the content, then run `skill-to-agents-md generate --detect --root .github/skills` to expose it to every agent.

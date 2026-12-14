# How do I use SKILL.md skills with an agent that only reads AGENTS.md?

Run `uvx skill-to-agents-md generate`. It adds a table to `AGENTS.md` with each skill's name, its description (when to use it) and the path to its `SKILL.md`. The agent reads the table, and opens a skill file only when the description matches the task.

The skill files stay where they are, so there is nothing to translate and nothing to link.

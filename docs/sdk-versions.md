# How do I tell a coding agent which SDK versions my project uses?

`generate --detect` adds a "Project versions" list to the block, built from your lockfiles:

```markdown
## Project versions

- azure-cosmos 4.9.0 (uv.lock)
- zod 3.23.8 (package-lock.json)
```

Only direct dependencies are listed. Agents are told in the agent snippet to use these versions and avoid newer APIs. Supported sources: `uv.lock`, `poetry.lock`, `package-lock.json`, `Cargo.lock` and `*.csproj`.

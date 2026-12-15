# Skills MCP

Serve a directory of [agent skills](https://agentskills.io/specification) over MCP.

```sh
python -m pip install .
skills-mcp --directory /path/to/skills
skills-mcp --directory /path/to/skills --transport streamable-http --host 127.0.0.1 --port 8000
```

The default transport is stdio. HTTP uses the streamable MCP endpoint at
`http://127.0.0.1:8000/mcp` by default. HTTP has no authentication; bind to
localhost unless access is otherwise protected.

Each skill lives in a subdirectory with a `SKILL.md` containing valid skill
frontmatter. Skills and supporting files are exposed as `skill://` resources,
and changes are picked up on subsequent requests. Resource access is also
available to tool-only clients.

The directory can also be set with `DIR_PATH` (default `/data/skills`).
`SERVER_TRANSPORT`, `SERVER_HOST`, `SERVER_PORT`, `SERVER_DEBUG` (set to `true`),
and `LOG_LEVEL` provide defaults for the corresponding CLI options; CLI
options take precedence.

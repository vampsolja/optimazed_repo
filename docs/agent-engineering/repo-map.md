# Repo map: a cheap project map

A repo map is a deterministic list of files, languages, tests, documentation and entry points. It helps an agent start reconnaissance without reading the entire repository. It is not a semantic graph and not a replacement for symbol search: the map shows where to look, not what the code actually does.

## When to use it

- A new task in an unfamiliar repository.
- You need to understand where tests, documentation, CI and entry points are.
- Context is limited and a full `find` or reading the tree is too expensive.
- You need to check whether tests or docs are missing from a task.

Do not use the map instead of precise search, reading the implementation and verifying behavior. For symbols, calls and dependencies, use `rg`, LSP/navigation and tests.

## Command

```bash
python3 scripts/repo_map.py --root .
python3 scripts/repo_map.py --root . --json
```

The script reads only file names and extensions. File contents are not read or sent anywhere. The directories `.git`, `.venv`, `node_modules`, `harness2`, `work`, `dist` and caches are skipped; symlink files are ignored.

## What to look at

1. **Languages and top-level dirs** — where code and documentation are concentrated.
2. **Entry points** — `README`, `AGENTS.md`, `pyproject.toml`, `package.json`, `Makefile`, `Dockerfile`, CI workflows.
3. **Tests** — whether tests exist and where they live.
4. **Docs** — which `.md` files exist; then open only the relevant ones.
5. **Truncated** — if there are more files than the limit, the map is incomplete; increase `--max-files` or narrow the root.

## Agent workflow

1. Build the map.
2. Choose 3–7 relevant paths.
3. Find symbols and calls with precise search.
4. Read only the needed ranges and tests.
5. Record the paths and limitations in the [context pack](../sdlc/templates/context-pack.md).
6. After a change, check whether new entry points, tests or docs have appeared.

## Limitations

- The map does not show dependencies, ownership or semantics.
- An extension does not always equal a language; unknown extensions fall into a separate category.
- The script uses a fixed skip list rather than `.gitignore`; for non-standard directories, narrow the root or extend the list. `build`, `dist`, `work`, `coverage` are skipped only at the top level so that nested source code is not lost.
- For very large monorepos the map may be incomplete; run the script separately for each root with `--json` and merge the results, or use a specialized code graph.
- Do not commit a personal map with local paths; generate it on demand.

## Relation to the code graph

A full code graph is useful for dependencies and cross-component queries, but it requires indexing and can be expensive. A repo map is a cheap first step that requires no LLM, embeddings or external service. If a project needs a permanent graph, store the schema version, mark edges as `EXTRACTED` or `INFERRED` and verify that the graph is not stale.

Related materials: [agent workflow](workflow.md), [subagent workflow](subagent-workflow.md), [MCP tool design](../mcp/tool-design.md).

---
name: cerebro
description: 'Guided setup and maintenance for the LIMET2-integrated CEREBRO (RAG on Qdrant). Use when the user says "/cerebro", "setup cerebro", "re-index", "cerebro status", or wants to register/index a project, query the RAG brain, or check collection status.'
user-invocable: true
allowed-tools: Read, Grep, Glob, Bash
---

# CEREBRO — integrated in LIMET2

CEREBRO lives **inside the LIMET2 repo** at `mcp/cerebro/`. There is no standalone
copy — never use `C:\software\CEREBRO` or `C:\Progetti\CEREBRO`.

- Registry: `mcp/projects.json` (gitignored). Each project → collection `CRB_<slug>`.
- Python: **system Python** (`py` → 3.13), never anaconda. Deps auto-installed by
  `dashboard/run.py` (`pip install -e .`; needs `[tool.setuptools] packages = []` in pyproject.toml).
- Qdrant: http://localhost:6333 · Ollama: http://localhost:11434 (model `nomic-embed-text`).

Language: respond in the user's language. All CLI commands run from the LIMET2 repo root.

## Interfaces

1. **MCP `cerebro`** (for the agent): `cerebro_search`, `cerebro_count`, `cerebro_list`, `cerebro_ingest`, `cerebro_register`.
2. **Dashboard** (for the user): `py dashboard/run.py` → Init (register) / Re-index (ingest + graphify).
3. **CLI** (manual): `py mcp/cerebro/query_qdrant.py …`, `register_project.py …`, `ingest_docs.py …`.

## Query (RAG)

Prefer the MCP tool `cerebro_search`. CLI fallback:

```
py mcp/cerebro/query_qdrant.py --project <slug> search "<query>" --limit 5
py mcp/cerebro/query_qdrant.py --project <slug> count
py mcp/cerebro/query_qdrant.py --project <slug> sources [PATTERN]
```

## Register a project

Via dashboard Init, or CLI:

```
py mcp/cerebro/register_project.py add <name> --docs <path1> [<path2> …] --root <root>
```

LIMET convention for docs paths: `docs` + `limet/changes` + `limet/archive`
(never the whole `limet/` root — it is framework meta-docs).
List / remove: `register_project.py list` / `remove <name>`.

## Re-index

Via dashboard Re-index (also refreshes Graphify). CLI fallback:

```
py mcp/cerebro/ingest_docs.py --project <name> [--force] [--prune]
```

Re-indexing belongs to the user, never the agent.

## Prerequisites (stop at first error)

```
py -c "import qdrant_client, requests, fastapi"   # deps present?
curl -s http://localhost:6333/collections          # Qdrant up?
curl -s http://localhost:11434                     # Ollama up?
```

- Qdrant down → `docker start qdrant`; still down → stop with the remedy.
- Ollama down → suggest `ollama serve`; stop until it responds.

## Quick diagnosis

| Symptom | Cause | Fix |
|---|---|---|
| `Connection refused :6333` | Qdrant down | `docker start qdrant` |
| `Connection refused :11434` | Ollama down | `ollama serve` |
| `ModuleNotFoundError: qdrant_client/urllib3` | deps missing | `py -m pip install -e .` |
| `Project not specified` | missing `--project` | add the flag |
| `count` = 0 after ingest | wrong/empty docs paths | `register_project.py list`, re-register |
| Stale results | docs changed | re-index (dashboard) |

## Fixed rules

- Only the integrated `mcp/cerebro/`. Never `C:\software\CEREBRO` or `C:\Progetti\CEREBRO`.
- Never run DELETE on Qdrant collections without double confirmation.
- Re-indexing and Graphify updates belong to the user.
- If Qdrant/Ollama unreachable, say so and proceed with the local docs.

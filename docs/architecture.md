# Architecture

## Overview

`jar-mcp-context` is an MCP (Model Context Protocol) server that manages ephemeral agent context. It runs as an HTTP server (Streamable HTTP), exposing tools that agents (via opencode, Claude Desktop, etc.) call to persist and retrieve context between sessions.

## Components

```
src/jar_mcp_context/
├── __main__.py    # Entry point — arg parsing, starts server
├── server.py      # FastMCP instance + tool registrations
├── tools.py       # Tool implementations (thin layer over storage)
├── storage.py     # FileBackend — CRUD over .md files + index.json
├── index.py       # index.json read/write with atomic ops + locks
├── markdown.py    # Frontmatter YAML parse/serialize
├── models.py      # Pydantic models (Entry, EntryMeta, ProjectMeta, etc.)
├── search.py      # Tag + substring matching
├── paths.py       # Path resolution for namespaces/categories/entries
├── config.py      # Settings from .env + env vars (pydantic-settings BaseSettings)
├── errors.py      # Exception hierarchy
├── api.py         # REST API endpoints
└── ui/            # Web UI (static files)
```

## Data flow (tool call)

```
Agent (opencode)
  │  MCP request (JSON via stdio or SSE/HTTP)
  ▼
FastMCP server
  │  @mcp.tool() decorator routes to tool function
  ▼
tools.py (e.g. tool_get_context)
  │  calls storage.py + search.py
  ▼
storage.py (FileBackend)
  │  reads .md files + index.json from ~/.jar-mcp-context/<namespace>/
  ▼
Returns response (JSON-serializable dict)
```

## Data flow (REST API / Web UI)

```
Browser / curl
  │  HTTP request (JSON)
  ▼
Starlette (Route / Mount)
  │  handler in api.py
  ▼
storage.py (FileBackend)
  │  reads/writes .md + index.json
  ▼
Returns JSON response
```

## Storage layout

```
~/.jar-mcp-context/       # JAR_MCP_CONTEXT_HOME
├── global/               # unnamed/fallback namespace
│   ├── index.json        # metadata cache (not content)
│   ├── .index.lock       # write lock for index.json
│   ├── sessions/
│   ├── tasks/
│   ├── problems/
│   ├── notes/
│   ├── patterns/
│   └── refs/
│       └── <id>.md       # each entry = one .md file
└── projects/
    └── <name>/
        ├── index.json
        ├── .index.lock
        ├── meta.json
        └── sessions/ tasks/ problems/ notes/ patterns/ refs/
```

## Concurrency

- **File-level locking** using `portalocker`:
  - Each `.md` write is protected by a sibling `.lock` file
  - `index.json` writes are protected by `.index.lock` per namespace
- **Atomic writes**: write to `.tmp` → `os.replace(tmp, target)` ensures readers never see partial writes
- **Reads are lock-free**: atomic writes guarantee consistency without read locks

## Transport decision

| Trade-off | stdio | Streamable HTTP (selected) |
|---|---|---|
| Multi-client | No (one per process) | Yes |
| Setup | Plug-and-play (opencode manages process) | Daemon must be running |
| Security | IPC only | Bind to 127.0.0.1 only |
| Web UI | No | REST API + static files at `/` |

Streamable HTTP was chosen because it supports multiple simultaneous clients and allows serving the built-in Web UI.

## REST API

The server exposes a REST API at `/api/*` (see README for endpoint list) and a Web UI at `/`. The REST API is implemented via `api.py` using Starlette `Route` and `Mount` registered alongside the MCP server.

## Configuración

La configuración del servidor se carga desde variables de entorno o desde un fichero `.env` en el directorio de trabajo, usando `pydantic-settings.BaseSettings`:

```python
# src/jar_mcp_context/config.py
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="JAR_MCP_CONTEXT_",
    )
    home: str = "~/.jar-mcp-context"   # JAR_MCP_CONTEXT_HOME
    host: str = "127.0.0.1"            # JAR_MCP_CONTEXT_HOST
    port: int = 8765                   # JAR_MCP_CONTEXT_PORT
```

## Convivencia con SDD

| Dónde | Qué vive |
|---|---|
| Repo: `docs/ADR-*.md`, `docs/contracts/` | Artefactos formales del proyecto |
| Repo: `.agent/specs/` | Specs estables aprobados |
| Repo: `.agents/plan/` | Planes efímeros |
| MCP: `sessions/ tasks/ problems/ notes/ patterns/` | Contexto efímero entre sesiones |
| MCP: `refs/` | Punteros (metadatos + file_ref) a artefactos del repo |

## Future

- **SQLite FTS5**: replace `index.json` with SQLite for full-text search; `.md` files unchanged
- **Web UI**: MCP client over SSE with dashboard

# Spec: jar-mcp-context

> **Estado:** Aprobado
> **Versión:** 1.0
> **Fecha:** 2026-07-08
> **Tipo:** Spec estable (fuente de verdad para la implementación)
> **Origen:** Conversación de diseño en `docs/claude-session.md` + aclaraciones del autor.

---

## 1. Propósito

Servidor MCP (Model Context Protocol) en Python, **independiente de cualquier repositorio**, que gestiona el **contexto efímero de agentes** entre sesiones (estado, decisiones menores, problemas, notas, patrones) e **indexa artefactos formales del repo** (ADRs, specs, contratos, convenciones) **sin duplicarlos** — solo guarda metadatos + ruta absoluta al fichero real.

Consumible desde **opencode** y cualquier cliente MCP-compatible (Claude Desktop, web UI propia futura).

## 2. Principios

1. **100% local.** Cero cloud, cero telemetría saliente, cero dependencias de red.
2. **Sin duplicación.** El repo es fuente de verdad de artefactos formales; el MCP es fuente de verdad del contexto efímero. El MCP nunca copia contenido del repo, lo referencia.
3. **Lectura quirúrgica.** `get_context` devuelve metadatos + summary, nunca contenido completo. El agente pide explícitamente con `get_entry`.
4. **Namespaces.** `global/` + `projects/<name>/`. Contexto compartido entre proyectos vs. contexto acotado a un proyecto.
5. **Ficheros legibles por humanos.** Cada entry es un `.md` con frontmatter YAML. Editable a mano, diffable en git si se desea versionar `JAR_MCP_CONTEXT_HOME`.
6. **Transporte agnóstico.** La lógica de tools no depende del transporte. El server arranca en HTTP por defecto (multi-cliente), stdio opcional para tests.

## 3. Stack técnico

- **Python** 3.10+
- **MCP Python SDK** v2 (`mcp[cli]`, clase `MCPServer`)
- **uv** como gestor de paquetes y entornos
- **Pydantic** v2 para modelos/schemas
- **pydantic-settings** v2 para configuración vía `.env` + variables de entorno
- **PyYAML** para frontmatter
- **portalocker** para file locking cross-platform
- **httpx** (dev) para tests de cliente HTTP
- **pytest** para tests

## 4. Decisiones de diseño cerradas

| # | Decisión | Valor |
|---|---|---|
| D1 | Ubicación almacenamiento | `~/.jar-mcp-context/` con override via env `JAR_MCP_CONTEXT_HOME` |
| D2 | Formato persistencia | Ficheros `.md` con frontmatter YAML + `index.json` de metadatos |
| D3 | Proyecto activo | `project` opcional → derivado de cwd basename, fallback a `global/` |
| D4 | Búsqueda v1 | Tag match (OR) + substring case-insensitive en title/description |
| D5 | Artefactos repo | Categoría `refs`: solo metadatos + `file_ref` absoluto, `get_entry` lee el fichero real del disco |
| D6 | Transporte | HTTP en `127.0.0.1:8765` por defecto (multi-cliente); flag `--stdio` para tests/compat |
| D7 | Concurrencia | `portalocker` locks por entry + atomic writes (tmp+rename) para `index.json` |
| D8 | Bind | Siempre loopback `127.0.0.1`. Nunca `0.0.0.0`. Puerto configurable via `JAR_MCP_CONTEXT_PORT` |

## 5. Layout de almacenamiento

Raíz: valor de env `JAR_MCP_CONTEXT_HOME` o `~/.jar-mcp-context/` por defecto.

```
~/.jar-mcp-context/
├── global/
│   ├── index.json
│   ├── sessions/
│   ├── tasks/
│   ├── problems/
│   ├── notes/
│   ├── patterns/
│   └── refs/
└── projects/
    └── <name>/
        ├── meta.json          # name, description, created_at
        ├── index.json
        ├── sessions/
        ├── tasks/
        ├── problems/
        ├── notes/
        ├── patterns/
        └── refs/
```

### 5.1 Estructura de un entry `.md`

Cada entry es un fichero markdown con frontmatter YAML:

```markdown
---
id: session-2026-07-08
title: Sesión ingestion quiniela
category: sessions
tags: [ingestion, celery]
description: Resumen corto para get_context
created_at: 2026-07-08T10:00:00Z
updated_at: 2026-07-08T12:00:00Z
status: open
file_ref: null
---
# Contenido markdown legible por humanos

Texto libre...
```

Para entries de categoría `refs`, `file_ref` contiene una ruta absoluta a un fichero del repo, y el body del `.md` está vacío o solo contiene notas internas del MCP (no el contenido del fichero referenciado).

### 5.2 Estructura de `index.json`

Caché de metadatos, regenerable escaneando los `.md`. Nunca contiene contenido completo.

```json
{
  "version": 1,
  "entries": {
    "session-2026-07-08": {
      "id": "session-2026-07-08",
      "title": "Sesión ingestion quiniela",
      "category": "sessions",
      "tags": ["ingestion", "celery"],
      "description": "Resumen corto para get_context",
      "status": "open",
      "file": "sessions/session-2026-07-08.md",
      "file_ref": null,
      "created_at": "2026-07-08T10:00:00Z",
      "updated_at": "2026-07-08T12:00:00Z"
    }
  }
}
```

### 5.3 Estructura de `meta.json` (solo projects/)

```json
{
  "name": "futbolbigdata",
  "description": "Plataforma de analytics de fútbol",
  "created_at": "2026-07-08T10:00:00Z"
}
```

## 6. Categorías

| Category | Contenido | ¿Vive en MCP? | `file_ref` |
|---|---|---|---|
| `sessions` | Resumen de cada sesión de trabajo | Sí | `null` |
| `tasks` | Estado/progreso de tareas (`status`: open/done/blocked) | Sí | `null` |
| `problems` | Problemas encontrados + soluciones aplicadas | Sí | `null` |
| `notes` | Decisiones menores, observaciones, contexto rápido | Sí | `null` |
| `patterns` | Patrones emergentes aún no dignos de ADR | Sí | `null` |
| `refs` | Puntero a fichero del repo (ADR/spec/contrato/convención) | Solo metadatos | ruta absoluta obligatoria |

## 7. Resolución de proyecto activo

Algoritmo (aplicado a todo tool con parámetro `project?`):

1. Si el tool recibe `project` explícito → usar `projects/<name>/`. Si no existe, error `ProjectNotFound`.
2. Si se omite → calcular `cwd_basename = basename(os.getcwd())`.
3. Si existe `projects/<cwd_basename>/` → usarlo.
4. Si no → operar sobre `global/`.

Esto permite que un agente trabajando en `C:/dev/projects/futbolbigdata` llame `get_context(topic="...")` sin pasar `project` y reciba contexto de `futbolbigdata` automáticamente.

## 8. Contrato de tools (I/O)

> Todos los `project?` son opcionales (ver §7).
> Todos los tools devuelven tipos JSON-serializables (dict, list, str).
> Errores se propagan como excepciones → el SDK las envuelve en `ToolError` → response error al cliente.

### 8.1 Tools de lectura (bajo coste de contexto)

#### `get_context`
```python
get_context(
    topic: str,
    project: str | None = None,
    tags: list[str] | None = None,
    limit: int = 10,
) -> dict
```
**Semántica:** devuelve entries relevantes para arrancar una sesión. Solo metadatos + description, **nunca contenido completo**.

**Matching (v1):** un entry matchea si:
- (algún tag del entry ∈ `tags` pedidos) **OR**
- (substring case-insensitive de `topic` aparece en `title` **o** `description`)

Si `topic` y `tags` son ambos vacíos/nulos → error de validación.

**Salida:**
```json
{
  "project": "futbolbigdata",
  "matches": [
    {
      "id": "session-2026-07-08",
      "title": "Sesión ingestion quiniela",
      "category": "sessions",
      "tags": ["ingestion", "celery"],
      "description": "Resumen corto...",
      "status": "open"
    }
  ],
  "count": 1,
  "hint": "Use get_entry to retrieve full content of specific entries"
}
```

#### `list_entries`
```python
list_entries(
    project: str | None = None,
    category: str | None = None,
    tags: list[str] | None = None,
) -> list[dict]
```
**Semántica:** lista entries con metadatos, sin contenido. Filtra por `category` y/o `tags` (OR).

**Salida:**
```json
[
  {
    "id": "session-2026-07-08",
    "title": "Sesión ingestion quiniela",
    "category": "sessions",
    "tags": ["ingestion"],
    "description": "...",
    "status": "open",
    "updated_at": "2026-07-08T12:00:00Z"
  }
]
```

#### `get_entry`
```python
get_entry(
    category: str,
    id: str,
    project: str | None = None,
) -> dict
```
**Semántica:** devuelve contenido completo de un entry.
- Para categoría `refs`: lee el fichero apuntado por `file_ref` del disco y lo devuelve en campo `content`. Si el fichero no existe → error `RefFileNotFound`.
- Para resto: lee el `.md` del MCP, devuelve body sin frontmatter en `content` + metadatos.

**Salida:**
```json
{
  "id": "ADR-0050",
  "title": "Quiniela schema design",
  "category": "refs",
  "tags": ["database", "schema"],
  "description": "10-table schema across four layers",
  "status": null,
  "content": "# ADR-0050: Quiniela Schema Design\n\n## Contexto\n...",
  "file_ref": "C:/dev/projects/futbolbigdata/docs/ADR-0050-quiniela-schema.md",
  "created_at": "2026-07-08T10:00:00Z",
  "updated_at": "2026-07-08T12:00:00Z"
}
```

### 8.2 Tools de escritura

#### `store_entry`
```python
store_entry(
    category: str,
    id: str,
    title: str,
    project: str | None = None,
    content: str | None = None,
    tags: list[str] | None = None,
    description: str | None = None,
    status: str | None = None,
    file_ref: str | None = None,
) -> dict
```
**Semántica:** crea un entry nuevo. Falla si ya existe (`EntryAlreadyExists`).

**Reglas por categoría:**
- `refs`: `file_ref` obligatorio (ruta absoluta). Se valida que el fichero exista en disco (`RefFileNotFound` si no). `content` se ignora. El body del `.md` queda vacío o con notas internas.
- Resto: `content` obligatorio. `file_ref` debe ser `null` (se ignora si se pasa).

**Acciones:**
1. Genera el fichero `.md` con frontmatter YAML auto (created_at/updated_at = now UTC ISO 8601).
2. Actualiza `index.json` atómicamente (tmp + rename bajo lock).

**Salida:** metadatos del entry creado (mismo formato que `get_entry` sin `content`).

#### `update_entry`
```python
update_entry(
    category: str,
    id: str,
    project: str | None = None,
    content: str | None = None,
    tags: list[str] | None = None,
    title: str | None = None,
    description: str | None = None,
    status: str | None = None,
) -> dict
```
**Semántica:** actualiza campos de un entry existente. Solo los campos pasados (no-None) se modifican. `file_ref` no es actualizable (las refs son estables; para cambiar el destino, delete + store). Falla si no existe (`EntryNotFound`).

**Acciones:**
1. Reescribe el `.md` con frontmatter actualizado + body nuevo (si `content`).
2. `updated_at` = now UTC.
3. Actualiza `index.json` atómicamente.

**Salida:** metadatos actualizados.

#### `delete_entry`
```python
delete_entry(
    category: str,
    id: str,
    project: str | None = None,
) -> dict
```
**Semántica:** borra el `.md` + remueve entrada del `index.json`. Idempotente si no existe (devuelve `{"deleted": false, "id": ..., "reason": "not_found"}`).

**Salida:**
```json
{ "deleted": true, "id": "session-2026-07-08", "category": "sessions" }
```

### 8.3 Tools de gestión

#### `init_project`
```python
init_project(
    name: str,
    description: str | None = None,
) -> dict
```
**Semántica:** crea la estructura de directorios `projects/<name>/` + `meta.json` + `index.json` vacío + subdirs por categoría. Falla si ya existe (`ProjectAlreadyExists`).

**Salida:**
```json
{
  "name": "futbolbigdata",
  "description": "Plataforma de analytics de fútbol",
  "path": "C:/Users/jar/.jar-mcp-context/projects/futbolbigdata",
  "created_at": "2026-07-08T10:00:00Z"
}
```

#### `list_projects`
```python
list_projects() -> list[dict]
```
**Salida:**
```json
[
  {
    "name": "futbolbigdata",
    "description": "Plataforma de analytics de fútbol",
    "entries_count": 42,
    "created_at": "2026-07-08T10:00:00Z"
  }
]
```

#### `delete_project`
```python
delete_project(
    name: str,
    force: bool = False,
) -> dict
```
**Semántica:** borra `projects/<name>/` recursivamente. Si `force=False` y tiene entries → error `ProjectNotEmpty`. Si `force=True` → borra todo.

**Salida:**
```json
{ "deleted": true, "name": "futbolbigdata", "entries_removed": 42 }
```

### 8.4 Errores

Todos heredan de `JarMcpContextError` (en `errors.py`) y se propagan como `ToolError` al cliente MCP.

| Error | Cuándo |
|---|---|
| `ProjectNotFound` | `project` explícito no registrado |
| `ProjectAlreadyExists` | `init_project` con nombre existente |
| `ProjectNotEmpty` | `delete_project(force=False)` con entries |
| `EntryNotFound` | `get_entry`/`update_entry`/`delete_entry` sobre id inexistente |
| `EntryAlreadyExists` | `store_entry` sobre id existente |
| `RefFileNotFound` | `refs`: `file_ref` apunta a fichero inexistente en disco |
| `InvalidCategory` | categoría fuera de la lista permitida |
| `ValidationError` | params inválidos (Pydantic) |

## 9. Transporte y runtime

### 9.1 Modo HTTP (default) — Streamable HTTP

```bash
python -m jar_mcp_context
# o: jar-mcp-context (tras uv tool install)
```
Arranca `FastMCP.run(transport="streamable-http")` en `http://127.0.0.1:8765/mcp`.
Este es el transporte MCP moderno (estándar) y el que opencode acepta mediante `"type": "remote"`.

**Env vars:**

Se cargan desde el entorno o desde un fichero `.env` en el directorio de trabajo (via `pydantic-settings`).

| Variable | Default | Descripción |
|---|---|---|
| `JAR_MCP_CONTEXT_HOME` | `~/.jar-mcp-context/` | Raíz de almacenamiento |
| `JAR_MCP_CONTEXT_HOST` | `127.0.0.1` | Bind host |
| `JAR_MCP_CONTEXT_PORT` | `8765` | Puerto |

Ver `.env.example` en la raíz del repo.

### 9.2 Modo SSE (legacy)

```bash
python -m jar_mcp_context --sse
```
Arranca transporte SSE en `http://127.0.0.1:8765/sse`. Útil para clientes que solo soporten SSE.

### 9.3 Modo stdio (tests / compat)

```bash
python -m jar_mcp_context --stdio
```
Arranca `FastMCP.run()` sobre stdio. Útil para tests aislados y clientes que prefieran stdio.

### 9.4 Concurrencia

- **File locking:** `portalocker.lock(file, LOCK_EX)` al escribir cualquier `.md` o `index.json`.
- **Atomic writes:** escribir a `<file>.tmp` → `os.replace(tmp, file)` (atómico en Windows y POSIX).
- **Locks por entry:** se lockea el fichero destino, no toda la raíz — permite escrituras paralelas a entries distintos.
- **`index.json`:** lockeo dedicado por namespace (`global/index.lock` o `projects/<name>/index.lock`) — una sola escritura del index por namespace a la vez, pero lecturas sin lock (file es inmutable durante read thanks to atomic replace).
- **Lecturas:** sin lock. Atomic replace garantiza que nunca se lee un fichero a mitad de escritura.

### 9.5 Gestión del daemon

El paquete **no** gestiona su propio daemon. Instrucciones en README para levantarlo por OS:

- **Windows:** `nssm install jar-mcp-context` o Task Scheduler con "at logon"
- **Linux:** systemd unit (`jar-mcp-context.service`)
- **macOS:** launchd plist (`~/Library/LaunchAgents/com.jar-mcp-context.plist`)

Si el daemon no corre, los clientes MCP simplemente no ven el server. Los ficheros en `JAR_MCP_CONTEXT_HOME` persisten intactos — no hay corrupción ni pérdida.

## 10. Integración con opencode

`opencode.json` (o `~/.config/opencode/opencode.json`):

**HTTP (Streamable HTTP)** — daemon aparte, multi-cliente:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "context": {
      "type": "remote",
      "url": "http://127.0.0.1:8765/mcp",
      "enabled": true
    }
  }
}
```

**Stdio** — sin daemon, opencode lanza el proceso:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "context": {
      "type": "local",
      "command": ["uv", "run", "--directory", "ABSOLUTE/PATH/TO/jar-mcp-context", "--with-editable", ".", "python", "-m", "jar_mcp_context", "--stdio"],
      "enabled": true,
      "env": { "JAR_MCP_CONTEXT_HOME": "~/.jar-mcp-context" }
    }
  }
}
```

**Nota sobre la sintaxis:**
- Los nombres de servidor MCP van **directamente** bajo `"mcp"`, no dentro de un wrapper `"servers"` (opencode no acepta `"mcp": {"servers": {...}}`).
- `"type"` solo acepta `"local"` o `"remote"`, nunca `"http"`.
- `"enabled": true` es opcional pero recomendado.

## 11. Convivencia con SDD

| Dónde | Qué vive | Quién lo escribe | Quién lo lee |
|---|---|---|---|
| Repo: `docs/ADR-*.md`, `docs/contracts/*.yaml` | Decisiones arquitectónicas formales, contratos | Humano + agente | Todos |
| Repo: `.agent/specs/*.spec.md` | Specs aprobados (estables) | Humano + agente | Agentes de build |
| Repo: `.agents/plan/*.plan.md` | Planes efímeros (desechables) | Agente | Solo el agente que lo generó |
| Repo: `.agent/memory/decisions.md` | Índice navegable de ADRs (resumen) | Humano + agente | Agentes, humano |
| MCP: `sessions/`, `tasks/`, `problems/`, `notes/`, `patterns/` | Contexto efímero entre sesiones | Agente | Agentes vía MCP |
| MCP: `refs/` | Punteros a artefactos del repo (solo metadatos + `file_ref`) | Agente (al detectar ADR/spec nuevo) | Agentes vía MCP |

**Flujo SDD con MCP integrado:**

1. **Humano define spec** → crea `.agent/specs/x.spec.md` en el repo. Opcionalmente el agente lo registra como `ref` en el MCP.
2. **Agente arranca sesión** → `get_context(topic="...")` → recibe refs relevantes + notas/sesiones previas. → `get_entry` sobre refs concretas para leer specs/ADRs del repo.
3. **Agente implementa** → si toma una decisión menor: `store_entry(category="notes", ...)`. Si resuelve un problema: `store_entry(category="problems", ...)`.
4. **Agente termina sesión** → `store_entry(category="sessions", content="Qué se hizo, qué quedó abierto")`.
5. **Cuando algo madura** → humano o agente promueve una `note` a ADR formal en `docs/`. El agente registra el ADR como `ref` en el MCP. La `note` original puede quedar o borrarse.

## 12. Layout del repo del proyecto

```
jar-mcp-context/
├── pyproject.toml
├── README.md
├── AGENTS.md
├── .gitignore
├── .agents/
│   ├── spec/
│   │   └── jar-mcp-context.spec.md       # este documento
│   └── plan/
│       └── implementation.plan.md
├── docs/
│   ├── architecture.md
│   ├── io-reference.md               # ejemplos I/O de cada tool
│   └── claude-session.md             # (existente)
├── src/jar_mcp_context/
│   ├── __init__.py
│   ├── __main__.py                   # arg parsing: HTTP (default) | --stdio
│   ├── server.py                     # MCPServer + registro de tools
│   ├── tools.py                      # implementación de cada tool
│   ├── storage.py                    # FileBackend: read/write .md + index.json + locks
│   ├── index.py                      # manejo del index.json
│   ├── markdown.py                   # frontmatter parse/serialize
│   ├── models.py                     # Pydantic: Entry, EntryMeta, ProjectMeta, ContextResult
│   ├── search.py                     # tag + substring matching
│   ├── paths.py                      # resolución root/project/category + cwd basename
│   ├── config.py                     # env vars, defaults
│   └── errors.py                     # JarMcpContextError + subclases
└── tests/
    ├── conftest.py                   # tmp JAR_MCP_CONTEXT_HOME fixture
    ├── test_storage.py
    ├── test_search.py
    ├── test_tools.py
    └── test_concurrency.py
```

## 13. Dependencias

### Runtime
- `mcp[cli]` >= 2.0
- `pydantic` >= 2.0
- `pydantic-settings` >= 2.0
- `pyyaml` >= 6.0
- `portalocker` >= 2.7

### Dev
- `pytest` >= 8.0
- `httpx` >= 0.27 (para tests de cliente HTTP)

## 14. Fuera de alcance (v1)

- Embeddings / vector search (post-MVP, fase 5)
- Gestión automática del daemon (delegada al usuario vía systemd/launchd/nssm)
- Autenticación en el server HTTP (bind a loopback es la única seguridad)
- Sincronización multi-máquina del `JAR_MCP_CONTEXT_HOME`
- Versionado automático de entries (edit history)

## 15. Criterios de aceptación del MVP

1. `uv run python -m jar_mcp_context` arranca server HTTP Streamable en `127.0.0.1:8765/mcp` sin error.
2. `uv run python -m jar_mcp_context --stdio` arranca server stdio sin error.
3. `uv run python -m jar_mcp_context --sse` arranca server SSE en `127.0.0.1:8765/sse` sin error.
4. Todos los tools de §8 responden según su contrato I/O.
5. `pytest` verde (storage, search, tools, concurrency).
6. opencode con `opencode.json` apuntando a `http://127.0.0.1:8765/mcp` puede llamar `init_project` + `store_entry` + `get_context` + `get_entry` end-to-end.
7. Dos clientes concurrentes pueden escribir entries distintos sin corrupción (`test_concurrency.py`).
8. Un entry `refs` con `file_ref` apuntando a un fichero real del repo: `get_entry` devuelve el contenido de ese fichero, no el body del `.md` del MCP.
9. README explica install, run (HTTP/stdio), daemon por OS, y config de opencode.

## 16. REST API endpoints

Además de los tools MCP, el servidor expone una REST API en `/api/*` para la Web UI y clientes HTTP directos:

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/api/projects` | Listar proyectos (incluye `global`) |
| `POST` | `/api/projects` | Crear proyecto |
| `DELETE` | `/api/projects/{name}` | Eliminar proyecto (`?force=true`) |
| `GET` | `/api/entries` | Listar entries con paginación y filtros |
| `POST` | `/api/entries` | Crear entry |
| `GET` | `/api/entries/{category}/{entry_id}` | Obtener entry completo |
| `PUT` | `/api/entries/{category}/{entry_id}` | Actualizar entry |
| `DELETE` | `/api/entries/{category}/{entry_id}` | Eliminar entry |

Parámetros de `GET /api/entries`:

| Query param | Tipo | Default | Descripción |
|---|---|---|---|
| `project` | string | `""` (global) | Namespace |
| `category` | string | — | Filtro por categoría |
| `search` | string | `""` | Búsqueda substring en title/description |
| `tags` | string | `""` | Filtro por tags separados por coma (OR) |
| `sort` | string | `updated_at` | Campo de ordenación |
| `order` | string | `desc` | `asc` o `desc` |
| `page` | int | `1` | Número de página |
| `page_size` | int | `20` | Items por página (max 100) |

Ver README para respuestas de ejemplo.

## 17. Uso desde otros proyectos (template AGENTS.md)

Para que los agentes de cualquier proyecto externo usen `jar-mcp-context`, el proyecto consumidor debe incluir en su `AGENTS.md` las instrucciones para sus agentes:

```markdown
# Contexto MCP

Este proyecto usa [jar-mcp-context](https://github.com/anomalyco/jar-mcp-context)
como servidor MCP para persistir contexto entre sesiones de agente.

## Tools disponibles

| Tool | Descripción |
|---|---|
| `get_context` | Obtener contexto relevante para arrancar sesión (metadatos + summaries) |
| `list_entries` | Listar entries con filtros |
| `get_entry` | Obtener entry completo (refs lee contenido del repo) |
| `store_entry` | Crear nueva entry |
| `update_entry` | Actualizar entry existente |
| `delete_entry` | Eliminar entry |
| `init_project` | Crear namespace de proyecto |
| `list_projects` | Listar proyectos registrados |
| `delete_project` | Eliminar proyecto |

## Flujo recomendado

1. **Inicio de sesión:** `get_context(topic="<tema>", project="<proyecto>")`
2. **Lectura:** `get_entry(category="<cat>", entry_id="<id>", project="<proyecto>")`
3. **Escritura:** `store_entry(category="notes|problems|tasks|sessions", ...)`
4. **Fin de sesión:** `store_entry(category="sessions", ...)`

## Categorías

`sessions`, `tasks`, `problems`, `notes`, `patterns`, `refs`

- Las categorías no-refs almacenan contenido directamente en el MCP.
- La categoría `refs` requiere `file_ref` (ruta absoluta a un fichero del repo); `get_entry` lee el contenido del repo, no una copia.

## Proyecto activo

El parámetro `project` es opcional. Si se omite, se deriva del basename del `cwd` del proceso que ejecuta el tool. Si no hay match, se opera sobre el namespace `global/`.

## Configuración opencode

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "context": {
      "type": "remote",
      "url": "http://127.0.0.1:8765/mcp",
      "enabled": true
    }
  }
}
```
```

## 18. Web UI

Ver `.agents/plan/ui.plan.md`. La UI:

- Se sirve desde el mismo server FastMCP (rutas custom `/`, `/static/`, `/api/*`).
- REST API via `@mcp.custom_route`.
- Vanilla JS + Alpine.js + marked.js, sin build step.
- CRUD completo sobre entries y proyectos.
- Toggle dark/light persistido en localStorage.
- Paginación, búsqueda, filtrado por tags y ordenación.
- Implementada en 7 sub-fases (U1-U7, ~8.5 h).

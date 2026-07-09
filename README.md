# jar-mcp-context

MCP server for managing ephemeral agent context across sessions. Runs as a local HTTP daemon (Streamable HTTP MCP); clients (opencode, Claude Desktop, custom UI) call tools to store and retrieve context.

**100% local. Zero cloud. Ficheros legibles.**

## Use case

Agents lose context between sessions. `jar-mcp-context` fills the gap:

| En el repo (git) | En jar-mcp-context (fuera del repo) |
|---|---|
| ADRs formales, specs, contratos | Sesiones, tareas, problemas, notas, patrones |
| Artefactos estables del proyecto | Contexto vivo entre sesiones |

Referencias a artefactos del repo (`refs`) no duplican contenido — solo guardan la ruta absoluta y metadatos.

## Quick start

```bash
git clone <this-repo> && cd jar-mcp-context
uv sync --extra dev
uv run python -m jar_mcp_context
```

Server starts on `http://127.0.0.1:8765/mcp` (Streamable HTTP).

## Install como herramienta

```bash
uv tool install .
jar-mcp-context --help
```

## Uso

### Run como daemon (HTTP — multi-cliente)

```bash
uv run python -m jar_mcp_context
```

Listen en `http://127.0.0.1:8765/mcp` (Streamable HTTP MCP). Acepta múltiples clientes simultáneos.

### Run como SSE (legacy)

```bash
uv run python -m jar_mcp_context --sse
```

Listen en `http://127.0.0.1:8765/sse`. Para clientes que solo soporten SSE.

### Run stdio (tests / single-client)

```bash
uv run python -m jar_mcp_context --stdio
```

### Configuración opencode

**HTTP (Streamable HTTP)** — recomendado, daemon aparte:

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

**Stdio** — sin daemon, opencode gestiona el proceso:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "context": {
      "type": "local",
      "command": ["uv", "run", "--directory", "C:/dev/projects/personal/jar-mcp-context", "--with-editable", ".", "python", "-m", "jar_mcp_context", "--stdio"],
      "enabled": true,
      "env": { "JAR_MCP_CONTEXT_HOME": "~/.jar-mcp-context" }
    }
  }
}
```

**Importante:** opencode NO acepta `"mcp": { "servers": {...} }` — los nombres de servidor van directamente bajo `"mcp"`. Tampoco acepta `"type": "http"` — usa `"local"` o `"remote"`.

### Gestión del daemon por OS

```bash
# Windows (Task Scheduler o nssm):
nssm install jar-mcp-context "C:\ruta\a\.venv\Scripts\python.exe" "-m jar_mcp_context"

# Linux (systemd):
# ~/.config/systemd/user/jar-mcp-context.service
[Unit]
Description=jar-mcp-context daemon
[Service]
ExecStart=%h/.local/bin/jar-mcp-context
Restart=always
[Install]
WantedBy=default.target

# macOS (launchd):
# ~/Library/LaunchAgents/com.jar-mcp-context.plist
```

### Configuración por entorno

| Variable | Default | Descripción |
|---|---|---|
| `JAR_MCP_CONTEXT_HOME` | `~/.jar-mcp-context/` | Raíz de almacenamiento |
| `JAR_MCP_CONTEXT_HOST` | `127.0.0.1` | Bind host |
| `JAR_MCP_CONTEXT_PORT` | `8765` | Puerto |

Estas variables pueden definirse en el entorno o en un fichero `.env` en la raíz del proyecto:

```env
JAR_MCP_CONTEXT_HOME=~/.jar-mcp-context
JAR_MCP_CONTEXT_HOST=127.0.0.1
JAR_MCP_CONTEXT_PORT=8765
```

Ver `.env.example` para la plantilla.

## Tools expuestos

| Tool | Descripción |
|---|---|
| `get_context` | Obtener contexto relevante para arrancar sesión (metadata + summaries, nunca contenido completo) |
| `list_entries` | Listar entries con filtros |
| `get_entry` | Obtener entry completo (refs → lee contenido del repo) |
| `store_entry` | Crear nueva entry |
| `update_entry` | Actualizar entry existente |
| `delete_entry` | Eliminar entry |
| `init_project` | Crear namespace de proyecto |
| `list_projects` | Listar proyectos registrados |
| `delete_project` | Eliminar proyecto |

Ver `docs/io-reference.md` para I/O detallado de cada tool.

## Categorías

| Category | Contenido |
|---|---|
| `sessions` | Resumen de cada sesión de trabajo |
| `tasks` | Estado/progreso de tareas (status: open/done/blocked) |
| `problems` | Problemas encontrados + soluciones aplicadas |
| `notes` | Decisiones menores, observaciones |
| `patterns` | Patrones emergentes |
| `refs` | Punteros a artefactos del repo (ADR/spec/contrato); `get_entry` lee el contenido del repo |

## REST API (Web UI)

Además de los tools MCP, el servidor expone una REST API en las rutas `/api/*` para la Web UI y clientes HTTP directos:

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/api/projects` | Listar proyectos (incluye `global`) |
| `POST` | `/api/projects` | Crear proyecto |
| `DELETE` | `/api/projects/{name}` | Eliminar proyecto (`?force=true`) |
| `GET` | `/api/entries` | Listar entries (paginated, sortable, filterable) |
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

La Web UI estática se sirve en `http://127.0.0.1:8765/`.

## Uso desde otros proyectos

Para que los agentes de **cualquier proyecto** usen `jar-mcp-context` como almacén de contexto, añade esto al `AGENTS.md` de ese proyecto:

```markdown
# Contexto MCP

Este proyecto usa [jar-mcp-context](https://github.com/anomalyco/jar-mcp-context)
como servidor MCP para persistir contexto entre sesiones de agente.

## Cómo usarlo

El servidor MCP expone tools que puedes llamar directamente:

### Al iniciar sesión

Siempre empieza con `get_context` para recuperar el estado previo del proyecto:

```
get_context(topic="<tema de la sesión>", project="<nombre-del-proyecto>")
```

Esto devuelve metadatos + summaries de entries relevantes. Si necesitas el contenido completo, usa `get_entry`.

### Durante la sesión

- `store_entry(category="notes", id="...", title="...", content="...", project="<proyecto>")`
  — guarda una decisión menor, observación o contexto rápido.
- `store_entry(category="problems", id="...", title="...", content="...", project="<proyecto>")`
  — registra un problema encontrado y cómo se resolvió.
- `store_entry(category="tasks", id="...", title="...", content="...", status="open", project="<proyecto>")`
  — registra una tarea con estado.

### Al finalizar sesión

```
store_entry(category="sessions", id="<fecha>", title="Sesión <fecha>",
    content="Qué se hizo, qué quedó pendiente, qué recordar",
    project="<nombre-del-proyecto>")
```

### Para referenciar artefactos del repo

Cuando el proyecto tiene ADRs, specs o contratos formales, registra un `ref`:

```
store_entry(category="refs", id="ADR-0050", title="Quiniela schema design",
    file_ref="C:/ruta/absoluta/al/repo/docs/ADR-0050.md",
    project="<nombre-del-proyecto>")
```

`get_entry` leerá el contenido del fichero real del repo, no una copia.

### Categorías disponibles

| Categoría | Contenido | ¿Requiere `file_ref`? |
|---|---|---|
| `sessions` | Resumen de sesión de trabajo | No |
| `tasks` | Estado/progreso de tareas | No |
| `problems` | Problemas + soluciones | No |
| `notes` | Decisiones menores, observaciones | No |
| `patterns` | Patrones emergentes | No |
| `refs` | Puntero a artefacto del repo | Sí (ruta absoluta) |

### Proyecto activo

Si omites `project`, el servidor lo deriva del **basename del directorio de trabajo** (`cwd`).
Si trabajas desde `C:/dev/projects/mi-proyecto`, se usará automáticamente el namespace `mi-proyecto`.
Si no existe, se opera sobre `global/`.
```

## Configuración de opencode para otros proyectos

En el `opencode.json` del proyecto consumidor, configura el MCP como servidor remoto apuntando al daemon:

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

## Arquitectura

Ver `docs/architecture.md`.

## Tests

```bash
uv run pytest -v
```

```
40 passed (all phases)
```

## Licencia

MIT

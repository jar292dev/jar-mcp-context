# AGENTS.md — guía para agentes que trabajan en jar-mcp-context

## Fuente de verdad

`.agents/spec/jar-mcp-context.spec.md` es el spec estable del proyecto.

## Cómo correr el proyecto

```bash
uv sync --extra dev                # instalar deps runtime + dev
uv run python -m jar_mcp_context   # arrancar server HTTP en :8765
uv run python -m jar_mcp_context --stdio  # arrancar server stdio
```

## Tests

```bash
uv run pytest -v             # todos los tests
uv run pytest tests/test_<area>.py -v  # tests de un área
```

## Convenciones de código

- Python 3.10+ (`str | None` en vez de `Optional[str]`, `from __future__ import annotations` en módulos que lo necesiten)
- Pydantic v2 (`BaseModel`) + pydantic-settings v2 (`BaseSettings`) para schemas y configuración
- Nombres snake_case en ficheros, funciones y variables
- Una clase por fichero en `errors.py` (excepciones planas, sin sub-módulos)
- Tests con pytest, usar `tmpdir` o `TemporaryDirectory` para aislar el almacenamiento
- No añadir dependencias nuevas sin revisar: `mcp`, `pydantic`, `pydantic-settings`, `pyyaml`, `portalocker`

## Configuración

Las variables de entorno se cargan desde `.env` (via pydantic-settings) automáticamente. Ver `.env.example`:

| Variable | Default | Descripción |
|---|---|---|
| `JAR_MCP_CONTEXT_HOME` | `~/.jar-mcp-context/` | Raíz de almacenamiento |
| `JAR_MCP_CONTEXT_HOST` | `127.0.0.1` | Bind host |
| `JAR_MCP_CONTEXT_PORT` | `8765` | Puerto |

## Conceptos clave

### Storage backend
Cada entry es un fichero `.md` con frontmatter YAML. El `index.json` es caché de metadatos. Los locks protegen escrituras concurrentes.

### Categorías
`sessions`, `tasks`, `problems`, `notes`, `patterns`, `refs`. La categoría `refs` referencia ficheros del repo via `file_ref` absoluto.

### Proyecto activo
Los tools reciben `project?` opcional. Si se omite, se deriva del `cwd` basename. Si no hay match, se opera sobre el namespace `global/`.

### Transporte
Por defecto Streamable HTTP en `127.0.0.1:8765`. `--sse` para SSE legacy, `--stdio` para tests. Nunca abrir a `0.0.0.0`.

### REST API
El servidor expone una REST API en `/api/*` para la Web UI. Endpoints: `GET/POST /api/projects`, `DELETE /api/projects/{name}`, `GET/POST /api/entries`, `GET/PUT/DELETE /api/entries/{category}/{entry_id}`. Ver README para parámetros completos.

## Documentación importante

- `.agents/spec/jar-mcp-context.spec.md` — especificación completa (contrato I/O, layout, decisiones)
- `.agents/plan/implementation.plan.md` — plan de implementación (efímero, puede cambiar)
- `docs/architecture.md` — decisiones arquitectónicas, componentes
- `docs/io-reference.md` — ejemplos de entrada/salida de cada tool

## Notas

- Los ficheros en `.agents/spec/` son **estables** — no modificarlos sin aprobación humana
- Los ficheros en `.agents/plan/` son **efímeros** — se reemplazan cada sesión
- Los ficheros en `docs/` son artefactos formales del proyecto

# Plan de implementación: jar-mcp-context

> **Estado:** Efímero / desechable
> **Versión:** 1.0
> **Fecha:** 2026-07-08
> **Spec de referencia:** `.agents/spec/mcp-context.spec.md`
> **Tipo:** Plan de trabajo del agente — NO es artefacto estable del proyecto.

---

## Resumen

Implementar el MVP de `jar-mcp-context` en 5 fases (~7 h). Criterios de aceptación en §15 de la spec.

## Fases

### Fase 0 — Scaffolding (~45 min)

**Objetivo:** proyecto arrancable con cero funcionalidad.

**Tareas:**
- [ ] `uv init` en la raíz del repo
- [ ] Escribir `pyproject.toml`:
  - `[project]` name=jar-mcp-context, version=0.1.0, requires-python=">=3.10"
  - dependencies: `mcp[cli]>=2.0`, `pydantic>=2.0`, `pyyaml>=6.0`, `portalocker>=2.7`
  - `[project.optional-dependencies]` dev: `pytest>=8.0`, `httpx>=0.27`
  - `[project.scripts]` jar-mcp-context = "jar_mcp_context.__main__:main"
  - `[build-system]` hatchling
  - `[tool.uv]` dev-dependencies
- [ ] Crear `src/mcp_context/__init__.py` (versión, exports mínimos)
- [ ] Crear `src/mcp_context/__main__.py` con arg parsing esqueleto:
  - `--stdio` flag (default: HTTP)
  - lee env `JAR_MCP_CONTEXT_HOST`/`JAR_MCP_CONTEXT_PORT`/`JAR_MCP_CONTEXT_HOME`
  - placeholder `mcp.run()` (sin tools aún)
- [ ] Crear `.gitignore` (`.venv/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`, `dist/`, `*.egg-info/`, `~/.jar-mcp-context/` si está dentro del repo)
- [ ] README.md mínima: título, install, run

**Verificación:**
```powershell
uv run python -m mcp_context          # arranca sin error (HTTP)
uv run python -m mcp_context --stdio  # arranca sin error (stdio)
```

### Fase 1 — Núcleo de almacenamiento con locks (~2 h)

**Objetivo:** `FileBackend` funcional con concurrencia segura.

**Tareas:**
- [ ] `src/mcp_context/config.py`:
  - `Settings` dataclass/pydantic: `home`, `host`, `port`, `transport`
  - `load_settings()` lee env vars con defaults
- [ ] `src/mcp_context/paths.py`:
  - `root_path(settings)` → `JAR_MCP_CONTEXT_HOME`
  - `project_path(settings, name)` → `root/projects/<name>`
  - `namespace_path(settings, project?)` → project o global
  - `category_path(namespace, category)` → `<namespace>/<category>`
  - `entry_path(namespace, category, id)` → `.md` path
  - `index_path(namespace)` → `index.json`
  - `resolve_project(settings, project?)` → algoritmo §7 de spec (cwd basename fallback)
- [ ] `src/mcp_context/errors.py`:
  - `McpContextError` base
  - Subclases: `ProjectNotFound`, `ProjectAlreadyExists`, `ProjectNotEmpty`, `EntryNotFound`, `EntryAlreadyExists`, `RefFileNotFound`, `InvalidCategory`, `ValidationError`
- [ ] `src/mcp_context/models.py` (Pydantic v2):
  - `Entry` (campos frontmatter + content opcional)
  - `EntryMeta` (campos del index.json)
  - `ProjectMeta`
  - `ContextResult` (salida de get_context)
  - `StoreEntryInput`, `UpdateEntryInput` (validación de params de tools)
  - Constante `CATEGORIES = {"sessions","tasks","problems","notes","patterns","refs"}`
- [ ] `src/mcp_context/markdown.py`:
  - `parse_markdown(text) -> (frontmatter_dict, body)`
  - `serialize_markdown(frontmatter_dict, body) -> text`
  - Frontmatter delimitado por `---` líneas
- [ ] `src/mcp_context/index.py`:
  - `load_index(namespace_path) -> dict`
  - `save_index(namespace_path, index)` — atomic write (tmp + rename) bajo lock
  - `upsert_entry(index, meta)`, `remove_entry(index, id)`, `get_entry_meta(index, id)`
- [ ] `src/mcp_context/storage.py` (`FileBackend`):
  - `init_project(name, description?)`
  - `list_projects()`
  - `delete_project(name, force)`
  - `store_entry(...)`: valida categoría, valida file_ref si refs, escribe `.md` con lock, actualiza index atómico
  - `get_entry(...)`: lee `.md`, parse frontmatter; si refs → lee `file_ref` del disco
  - `list_entries(...)`: lee index, filtra
  - `update_entry(...)`: lee, modifica, escribe con lock, index atómico
  - `delete_entry(...)`: borra `.md`, actualiza index atómico
  - Atomic write helper: `_atomic_write(path, content)` → tmp + `os.replace`
  - Lock helper: `_with_lock(path, fn)` → `portalocker`

**Verificación:**
```powershell
uv run pytest tests/test_storage.py -v
uv run pytest tests/test_concurrency.py -v   # dos hilos, mismo entry, sin corrupción
```

### Fase 2 — Búsqueda (~45 min)

**Objetivo:** matching tag + substring operativo.

**Tareas:**
- [ ] `src/mcp_context/search.py`:
  - `match_entry(meta, topic?, tags?) -> bool`:
    - Si `tags` no vacío: True si intersección con meta.tags no vacía
    - Si `topic`: True si substring case-insensitive en `title` o `description`
    - OR de ambas condiciones
  - `search_entries(entries: list[EntryMeta], topic?, tags?, limit=10) -> list[EntryMeta]`
  - Orden: por `updated_at` desc, limit default 10

**Verificación:**
```powershell
uv run pytest tests/test_search.py -v
```

### Fase 3 — Tools MCP + servidor (~2 h)

**Objetivo:** servidor MCP HTTP funcional con todos los tools de §8 de la spec.

**Tareas:**
- [ ] `src/mcp_context/tools.py`:
  - Una función por tool de la spec (§8.1, §8.2, §8.3)
  - Cada función valida params con Pydantic, llama a `FileBackend`, devuelve dict/list/str
  - Errores: raise subclase de `McpContextError` (el SDK las envuelve en `ToolError`)
- [ ] `src/mcp_context/server.py`:
  - `mcp = MCPServer("jar-mcp-context")`
  - Registrar cada tool con `@mcp.tool()`:
    - `get_context`, `list_entries`, `get_entry`
    - `store_entry`, `update_entry`, `delete_entry`
    - `init_project`, `list_projects`, `delete_project`
  - Cada tool expone docstring clara (es lo que ve el agente cliente) — copiar descripción de §8 de la spec
  - Lifespan: instanciar `FileBackend` con `Settings` al arrancar, exponer via Context
- [ ] `src/mcp_context/__main__.py` (completar):
  - `main()`:
    - parse `--stdio` flag
    - cargar `Settings`
    - si stdio: `mcp.run()` (default transport)
    - si HTTP: `mcp.run(transport="http", host=settings.host, port=settings.port)`
  - Healthcheck endpoint: registrar ruta `/health` fuera de MCP si el SDK lo permite, o documentar que se hace via FastAPI wrapper si es necesario
- [ ] `tests/test_tools.py`:
  - Tests unitarios por tool (llaman directamente a las funciones de `tools.py` con FileBackend tmp)
  - Test end-to-end: cliente HTTP (httpx) → init_project + store_entry + get_context + get_entry

**Verificación:**
```powershell
uv run pytest tests/test_tools.py -v
uv run python -m mcp_context          # server up
# desde opencode u otro cliente MCP HTTP: init_project + store_entry + get_context + get_entry
```

### Fase 4 — Docs + integración (~1.5 h)

**Objetivo:** proyecto documentado e integrado en opencode.

**Tareas:**
- [ ] `README.md` completo:
  - Qué es, por qué
  - Install: `uv tool install .` o `uv run python -m mcp_context`
  - Run HTTP: comando + env vars
  - Run stdio: comando
  - Daemon por OS: Windows (nssm/Task Scheduler), Linux (systemd unit ejemplo), macOS (launchd plist ejemplo)
  - Config opencode: snippet `opencode.json` HTTP
  - Estructura de almacenamiento (§5 de spec)
  - Categorías (§6)
  - Flujo SDD con MCP (§11)
  - Limitaciones v1 (§14)
- [ ] `AGENTS.md` (raíz del repo):
  - Guía para agentes que editen este repo
  - Cómo correr tests: `uv run pytest`
  - Cómo correr el server: `uv run python -m mcp_context`
  - Typecheck/lint si se configura (ruff/mypy opcional)
  - Convenciones: nombres de ficheros, estilo, no añadir dependencias sin pensar
  - Referencia a `.agents/spec/mcp-context.spec.md` como fuente de verdad
  - Nota: `.agents/plan/` es efímero
- [ ] `docs/architecture.md`:
  - Diagrama de componentes (storage, tools, server, transport)
  - Flujo de datos de un tool call
  - Concurrencia y locks
  - Decisión HTTP vs stdio (§9 de spec)
  - Futuro: SQLite FTS5 (fase 5), Web UI (fase 6)
- [ ] `docs/io-reference.md`:
  - Por cada tool: firma, ejemplo de input, ejemplo de output, errores posibles
  - Casos edge: refs con file_ref inexistente, project omitido con cwd no registrado, etc.

**Verificación:**
- Daemon corriendo (vía instrucciones del README)
- opencode con `opencode.json` HTTP ve los tools y puede llamarlos
- Docs revisadas por humano

### Fase 5 — (futuro, post-MVP) SQLite FTS5

- Reemplazar `index.json` por SQLite (`jar-mcp-context.db` por namespace)
- Tabla `entries` con metadatos + FTS5 sobre `title`+`description`+tags
- Los `.md` no cambian — solo el index pasa a ser SQLite
- `storage.py` y `index.py` se refactorizan; `tools.py` no cambia
- Búsqueda real con ranking

### Fase 6 — Web UI

Ver `.agents/plan/ui.plan.md` para el plan completo.

**Resumen:** REST API via `@mcp.custom_route` + Alpine.js SPA sin build step.
7 sub-fases (U1-U7) detalladas en el plan UI, ~8.5 h total.

---

## Orden de ejecución

```
Fase 0 → Fase 1 → Fase 2 → Fase 3 → Fase 4
                                      ↓
                          (MVP entregado)
                                      ↓
                           Fase 6 — Web UI
                           (ver ui.plan.md)
                                      ↓
                      Fase 5 — SQLite (cuando se necesite)
```

## Notas para el agente implementador

- **Fuente de verdad:** `.agents/spec/mcp-context.spec.md`. Si hay conflicto entre este plan y la spec, gana la spec.
- **Tests desde el inicio:** cada fase termina con `pytest` verde. No acumular deuda de tests.
- **No añadir dependencias** fuera de las listadas en §13 de la spec sin justificar.
- **No tocar `.agents/spec/`** durante la implementación — es estable. Si se descubre algo nuevo, documentarlo en el plan y discutirlo con el humano.
- **Commits:** uno por fase, mensaje siguiendo convención del repo (si no hay convención, `feat: <fase>`).
- **Errores comunes a evitar:**
  - Olvidar atomic writes en `index.json` → corrupción bajo concurrencia
  - No validar `file_ref` absoluto en `refs` → paths relativos se rompen
  - Mezclar contenido del repo en entries no-`refs` → duplicación
  - Hardcodear rutas → usar `paths.py` siempre

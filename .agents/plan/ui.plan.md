# Plan: Capa UI para jar-mcp-context

> **Estado:** Efímero / desechable
> **Versión:** 1.0
> **Fecha:** 2026-07-08
> **Spec de referencia:** `.agents/spec/mcp-context.spec.md`
> **Plan de backend:** `.agents/plan/implementation.plan.md`

---

## 1. Arquitectura general

```
http://127.0.0.1:8765
├── /mcp              → MCP protocol (agentes, sin cambios)
├── /                 → index.html (UI shell)
├── /static/*         → CSS, JS, assets
└── /api/*            → REST API (consume la UI)
    ├── GET    /api/projects
    ├── POST   /api/projects
    ├── DELETE /api/projects/{name}
    ├── GET    /api/entries?project=&category=&search=&tags=&sort=&order=&page=&page_size=
    ├── GET    /api/entries/{category}/{id}?project=
    ├── POST   /api/entries
    ├── PUT    /api/entries/{category}/{id}?project=
    └── DELETE /api/entries/{category}/{id}?project=
```

Un proceso, un puerto. Tools MCP no se tocan. La UI es un cliente más del storage, via REST.

## 2. Stack

| Componente | Tecnología | Origen |
|---|---|---|
| Reactividad | Alpine.js 3.x (14KB) | CDN `unpkg.com/alpinejs` |
| Markdown render | marked.js (28KB) | CDN `cdn.jsdelivr.net/npm/marked` |
| CSS | CSS puro + variables | Sin framework, sin Tailwind |
| API calls | `fetch()` nativo | Sin axios |
| Build step | **Ninguno** | Sin npm, sin vite, sin bundler |
| Dependencias Python extra | **Ninguna** | Starlette ya viene con `mcp[cli]` |

## 3. REST API design

### `GET /api/projects`

```json
[
  {"name": "futbolbigdata", "description": "...", "entries_count": 42, "created_at": "..."},
  {"name": "global", "description": "Global namespace", "entries_count": 5, "created_at": ""}
]
```

`global` es un proyecto virtual que mapea al namespace `global/` del storage. Siempre aparece.

### `GET /api/entries`

| Query param | Default | Descripción |
|---|---|---|
| `project` | `global` | Nombre del proyecto o `global` |
| `category` | (todas) | sessions, tasks, problems, notes, patterns, refs |
| `search` | (vacío) | Substring case-insensitive en title/description/id |
| `tags` | (vacío) | Lista separada por comas, OR match |
| `sort` | `updated_at` | `updated_at`, `created_at`, `title`, `id` |
| `order` | `desc` | `asc` o `desc` |
| `page` | `1` | Número de página |
| `page_size` | `20` | Items por página (max 100) |

Respuesta:

```json
{
  "entries": [
    {
      "id": "n1",
      "title": "Note 1",
      "category": "notes",
      "tags": ["database"],
      "description": "Short summary",
      "status": "open",
      "created_at": "2026-07-01T10:00:00Z",
      "updated_at": "2026-07-08T12:00:00Z"
    }
  ],
  "total": 42,
  "page": 1,
  "page_size": 20,
  "total_pages": 3
}
```

Los entries no incluyen `content` en el listado. Solo metadatos.

### `GET /api/entries/{category}/{id}?project=`

Igual que el MCP `get_entry` pero via REST. Devuelve el entry completo con `content`. Para `refs`, el contenido se lee del fichero del repo (misma lógica que `storage.get_entry`).

### `POST /api/entries`

Body JSON:

```json
{
  "project": "futbolbigdata",
  "category": "notes",
  "id": "n47",
  "title": "Note title",
  "content": "# Body markdown...",
  "tags": ["database", "schema"],
  "description": "Short summary",
  "status": null,
  "file_ref": null
}
```

Para `refs`: `file_ref` obligatorio, `content` se ignora.

### `PUT /api/entries/{category}/{id}?project=`

Body JSON con campos a actualizar (solo los enviados se modifican):

```json
{
  "title": "Updated title",
  "tags": ["new-tag"],
  "content": "# New body...",
  "description": "Updated summary",
  "status": "done"
}
```

### `DELETE /api/entries/{category}/{id}?project=`

```json
{ "deleted": true, "id": "n1", "category": "notes" }
```

Idempotente: si no existe, `deleted: false`.

### `POST /api/projects`

```json
{ "name": "new-project", "description": "Optional description" }
```

### `DELETE /api/projects/{name}?force=false`

```json
{ "deleted": true, "name": "futbolbigdata", "entries_removed": 42 }
```

## 4. UI layout (dark/light toggle)

```
┌─────────────────────────────────────────────────────────────┐
│  jar-mcp-context                       [☀/🌙]    [↻ Refresh]    │
├──────────────┬──────────────────────────────────────────────┤
│  SIDEBAR     │  MAIN AREA                                    │
│              │                                                │
│ Project:     │  ┌─ Toolbar ────────────────────────────────┐ │
│ [▼ dropdown] │  │ [Search____] [Tags____] [Sort▼] [Order▼] │ │
│              │  │                           Page 1/3 (42)  │ │
│ CATEGORIES   │  ├───────────────────────────────────────────┤ │
│ ▸ sessions   │  │ ┌────┬──────────┬──────┬────────┬──────┐ │ │
│   (12)       │  │ │ ID │ Title    │ Tags │ Status │ Date │ │ │
│ ▸ tasks      │  │ ├────┼──────────┼──────┼────────┼──────┤ │ │
│   (8)        │  │ │ n1 │ Note 1   │ a,b  │ open   │ 7/8  │ │ │
│ ▸ problems   │  │ │ n2 │ Note 2   │ c    │ done   │ 7/7  │ │ │
│   (3)        │  │ │ .. │ ...      │ ...  │ ...    │ ...  │ │ │
│ ▸ notes      │  │ └────┴──────────┴──────┴────────┴──────┘ │ │
│   (15)       │  │ [← Prev]  [1] [2] [3]  [Next →]          │ │
│ ▸ patterns   │  └───────────────────────────────────────────┘ │
│   (4)        │                                                │
│ ▸ refs       │  ┌─ Detail / Editor ────────────────────────┐ │
│   (0)        │  │ # Entry Title              [✎ Edit] [🗑]  │ │
│              │  │ tags: [a] [b]  status: open               │ │
│  [ + New ]   │  │                                            │ │
│              │  │ Rendered markdown content...               │ │
│              │  │                                            │ │
│              │  │ ── Edit mode ──                             │ │
│              │  │ Title:   [_______________]                 │ │
│              │  │ Tags:    [_______________]                 │ │
│              │  │ Status:  [▼]                                │ │
│              │  │ ┌── Content (textarea) ──────────────────┐ │ │
│              │  │ | # Markdown editor...                  │ │ │
│              │  │ |                                        │ │ │
│              │  │ └────────────────────────────────────────┘ │ │
│              │  │ [Save]  [Cancel]                           │ │
│              │  └────────────────────────────────────────────┘ │
└──────────────┴──────────────────────────────────────────────┘
```

### 4.1 Toggle dark/light

Botón en la cabecera derecha. Persistido en `localStorage`.

```css
/* CSS variables para ambos temas */
:root[data-theme="dark"] {
  --bg-primary: #1a1a2e;
  --bg-secondary: #16213e;
  --bg-surface: #0f3460;
  --text-primary: #e0e0e0;
  --text-secondary: #a0a0a0;
  --accent: #6A0E8C;
  --accent-hover: #8B0DBF;
  --border: #2a2a4a;
  --hover: #1a1a3e;
  --danger: #e74c3c;
  --success: #2ecc71;
}

:root[data-theme="light"] {
  --bg-primary: #ffffff;
  --bg-secondary: #f5f7fa;
  --bg-surface: #ffffff;
  --text-primary: #1a1a2e;
  --text-secondary: #666680;
  --accent: #6A0E8C;
  --accent-hover: #8B0DBF;
  --border: #d1d5db;
  --hover: #f0f0f5;
  --danger: #e74c3c;
  --success: #27ae60;
}
```

Todo el CSS usa `var(--*)`. Cero colores hardcodeados. El toggle JS:

```js
init() {
  const saved = localStorage.getItem('jar-mcp-context-theme') || 'dark';
  document.documentElement.setAttribute('data-theme', saved);
  this.theme = saved;
},
toggleTheme() {
  this.theme = this.theme === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', this.theme);
  localStorage.setItem('jar-mcp-context-theme', this.theme);
}
```

### 4.2 Flujo de estados (Alpine.js)

**Componentes Alpine.js:**

| Componente | Data | Descripción |
|---|---|---|
| `ui` | `theme, projects, selectedProject, categories, selectedCategory, entries, total, page, pageSize, totalPages, search, tags, sort, order, selectedEntry, editing, creating, loading, error` | Controlador principal |
| `deleteModal` | `show, target` | Modal de confirmación |

**Transiciones:**
1. **Init** → `fetchProjects()` → dropdown projects + sidebar categories (counts via `list_entries` per category)
2. **Select project** → re-fetch categories counts + clear selectedCategory → `fetchEntries()`
3. **Select category** → `fetchEntries(category=selectedCategory)`
4. **Search/Sort/Page change** → `fetchEntries()` with new params
5. **Click entry** → `fetchEntry(id)` → `renderMarkdown(content)`
6. **Click Edit** → `editing = true` → form fields populated
7. **Click Save** → `PUT /api/entries/...` → on success: `editing = false`, re-fetch entry + list
8. **Click Delete** → `deleteModal.show = true`
9. **Confirm Delete** → `DELETE /api/entries/...` → on success: `selectedEntry = null`, re-fetch list
10. **Click Create** → `creating = true` → form empty
11. **Submit Create** → `POST /api/entries` → on success: `creating = false`, re-fetch list + categories

**markdown rendering:** `marked.parse(content)` inyectado como HTML con `x-html`.

## 5. Estructura de ficheros

```
src/mcp_context/
├── __init__.py
├── __main__.py          # sin cambios
├── config.py            # sin cambios
├── errors.py            # sin cambios
├── paths.py             # sin cambios
├── models.py            # añadir PaginatedEntries
├── storage.py           # sin cambios
├── search.py            # sin cambios
├── index.py             # sin cambios
├── markdown.py          # sin cambios
├── server.py            # importar + llamar register_api_routes
├── tools.py             # sin cambios
├── api.py               # NUEVO — REST endpoints
└── ui/
    ├── __init__.py
    └── static/
        ├── index.html   # NUEVO — UI shell
        ├── styles.css   # NUEVO — tema dark/light + layout
        └── app.js       # NUEVO — lógica Alpine.js
```

## 6. Dependencias

### Runtime (Python) — sin cambios
- `mcp[cli]` (Starlette viene incluido)
- `pydantic`, `pyyaml`, `portalocker`

### CDN (navegador, no empaquetado)
- `https://unpkg.com/alpinejs@3.x.x/dist/cdn.min.js`
- `https://cdn.jsdelivr.net/npm/marked/marked.min.js`

## 7. Fases de implementación

| Fase | Alcance | Salida verificable | Estim. |
|---|---|---|---|
| **U1 — REST API** | `api.py` con todos los endpoints. Paginación/sorting/search sobre resultados de `list_entries`. Registrar en `server.py` via `@mcp.custom_route`. Tests con httpx. | `curl GET /api/projects` y `GET /api/entries` responden JSON correcto | 1.5 h |
| **U2 — Serving estático** | `Route("/")` sirve `index.html`. `Mount("/static")` sirve CSS/JS. Starlette `StaticFiles` + `HTMLResponse`. | `http://127.0.0.1:8765/` devuelve HTML 200 | 30 min |
| **U3 — UI Shell + Sidebar + Toggle** | `index.html` con layout (sidebar + main). `styles.css` tema dark/light con CSS variables + toggle. `app.js` con Alpine.js: cargar proyectos, dropdown, sidebar con categorías + counts. Theme persistido en localStorage. | Sidebar funcional, toggle persiste, seleccionar proyecto + categoría carga lista | 1.5 h |
| **U4 — List view + filtering** | Tabla de entries con search, tags filter, sort, order, pagination. Fetch a `/api/entries?...`. Controles de paginación. Estados loading/empty/error. | Lista con filtros y paginación operativa | 1.5 h |
| **U5 — Detail view + markdown** | Panel de detalle al clickar un entry. Render markdown con marked.js. Mostrar metadata (tags, status, dates, file_ref). Para `refs` mostrar file_ref + contenido. | Detalle renderiza markdown correctamente | 1 h |
| **U6 — Editor + Create + Delete** | Modo edición (textarea + campos metadata). Botón Create (form vacío). Delete con confirmación modal. Save → PUT/POST → re-fetch. Toast notifications. | CRUD completo funcional | 1.5 h |
| **U7 — Empty states + polish** | Mensajes para estados vacíos (sin proyectos, sin entries en categoría). Loading spinners. Error toasts con reintento. Verificar que todos los componentes respetan CSS variables. | UI robusta sin estados rotos, todo respeta tema | 1 h |

**Total: ~8.5 h**

## 8. Decisiones técnicas

| # | Decisión | Razón |
|---|---|---|
| D1 | Alpine.js via CDN | Sin build step, 14KB, suficiente reactividad |
| D2 | marked.js via CDN | Render markdown JS sin dependencia Python |
| D3 | REST API en `api.py` separado de `tools.py` | Separación clara: agentes (MCP) vs UI (REST) |
| D4 | Paginación en capa API, no en storage | `list_entries` lee index.json (rápido). Para volúmenes previstos (decenas-centenares), filtrar en Python es instantáneo. Si crece, se mueve a SQLite (fase 5 del plan original) |
| D5 | Toggle dark/light con CSS variables | Sin librería extra. Persistido en localStorage. Dark por defecto |
| D6 | Sin auth en REST | Bind a 127.0.0.1, misma política que MCP |
| D7 | `global` como proyecto virtual | La UI trata `global` como un proyecto más. Internamente `project=None` mapea a namespace `global/` |
| D8 | Editar refs: solo metadata | `file_ref` no editable (apunta a fichero del repo). UI permite editar tags/description/status pero no content ni file_ref |

## 9. OUT of scope (v1 UI)

- Auth/usuarios
- Búsqueda semántica (FTS/embeddings)
- WebSockets para push real-time — polling tras mutación es suficiente
- Editor WYSIWYG markdown — textarea plano + preview es suficiente
- Export/import bulk
- Drag & drop reordering
- i18n

## 10. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| CDN bloqueado (offline) | Fallback opcional: descargar Alpine.js + marked.js al build y empaquetarlos en `ui/static/vendor/`. Para v1, CDN y si falla, mostrar textarea sin render markdown |
| `@mcp.custom_route` no soporta `Mount` | Si el decorator solo acepta `Route`, append directo a `mcp._custom_starlette_routes.append(Mount(...))` |
| Starlette `StaticFiles` no encuentra el dir | Usar `importlib.resources.files(__package__) / "ui/static"` para localizar el dir relativo al paquete |
| Route collision `/` vs `/mcp` | `Route("/", methods=["GET"])` es específica, no catch-all. Custom routes se añaden después de MCP routes — `/mcp` siempre gana |

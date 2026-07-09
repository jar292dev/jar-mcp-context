from __future__ import annotations

import json
import os
from typing import Any

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles
from starlette.responses import HTMLResponse

from jar_mcp_context.errors import JarMcpContextError
from jar_mcp_context.models import EntryMeta, PaginatedResponse
from jar_mcp_context.paths import CATEGORIES, resolve_project
from jar_mcp_context.search import search_entries
from jar_mcp_context.server import _get_stored_settings
from jar_mcp_context.storage import (
    delete_entry as storage_delete_entry,
    delete_project as storage_delete_project,
    get_entry as storage_get_entry,
    init_project as storage_init_project,
    list_entries as storage_list_entries,
    list_projects as storage_list_projects,
    store_entry as storage_store_entry,
    update_entry as storage_update_entry,
)


_STATIC_DIR = os.path.join(os.path.dirname(__file__), "ui", "static")


def _paginate_sort(
    entries: list[EntryMeta],
    search: str = "",
    tags: list[str] | None = None,
    sort: str = "updated_at",
    order: str = "desc",
    page: int = 1,
    page_size: int = 20,
) -> dict[str, Any]:
    if search or tags:
        matched = search_entries(
            entries,
            topic=search.strip() or None,
            tags=tags or None,
            limit=len(entries),
        )
    else:
        matched = list(entries)

    valid_sort = {"updated_at", "created_at", "title", "id"}
    if sort not in valid_sort:
        sort = "updated_at"
    reverse = order == "desc"
    matched.sort(key=lambda e: (getattr(e, sort, "") or ""), reverse=reverse)

    total = len(matched)
    total_pages = max(1, (total + page_size - 1) // page_size)
    page = max(1, min(page, total_pages))
    start = (page - 1) * page_size
    end = start + page_size

    return PaginatedResponse(
        entries=[e.model_dump(exclude={"file"}) for e in matched[start:end]],
        total=total, page=page, page_size=page_size, total_pages=total_pages,
    ).model_dump()


def _resolve(project: str) -> str | None:
    return None if project in ("", "global") else project


async def _json_body(request: Request) -> dict[str, Any]:
    body = await request.body()
    return json.loads(body) if body else {}


async def _json_error(msg: str, status: int = 400) -> JSONResponse:
    return JSONResponse({"error": msg}, status_code=status)


async def _handle_list_projects(request: Request) -> JSONResponse:
    settings = _get_stored_settings()
    projects = storage_list_projects(settings)
    global_entries = len(storage_list_entries(settings, project=None))
    projects.insert(0, {
        "name": "global",
        "description": "Global namespace (no project)",
        "entries_count": global_entries,
        "created_at": "",
    })
    return JSONResponse(projects)


async def _handle_create_project(request: Request) -> JSONResponse:
    settings = _get_stored_settings()
    body = await _json_body(request)
    name = body.get("name", "")
    if not name:
        return await _json_error("name is required")
    try:
        meta = storage_init_project(settings, name, description=body.get("description"))
        return JSONResponse(meta.model_dump(), status_code=201)
    except JarMcpContextError as e:
        return await _json_error(str(e), 409 if "already" in str(e).lower() else 400)


async def _handle_delete_project(request: Request) -> JSONResponse:
    settings = _get_stored_settings()
    name = request.path_params.get("name", "")
    force = request.query_params.get("force", "false").lower() == "true"
    try:
        result = storage_delete_project(settings, name, force=force)
        return JSONResponse(result)
    except JarMcpContextError as e:
        return await _json_error(str(e), 409 if "not empty" in str(e).lower() else 404)


async def _handle_list_entries(request: Request) -> JSONResponse:
    settings = _get_stored_settings()
    project = request.query_params.get("project", "")
    category = request.query_params.get("category") or None
    search = request.query_params.get("search", "")
    tags_str = request.query_params.get("tags", "")
    sort = request.query_params.get("sort", "updated_at")
    order = request.query_params.get("order", "desc")
    try:
        page = int(request.query_params.get("page", "1"))
        page_size = int(request.query_params.get("page_size", "20"))
        page_size = min(max(page_size, 1), 100)
    except ValueError:
        page = 1
        page_size = 20
    project_param = _resolve(project)
    if project_param:
        try:
            resolve_project(settings, project_param)
        except JarMcpContextError as e:
            return await _json_error(str(e), 404)
    tags = [t.strip() for t in tags_str.split(",") if t.strip()] if tags_str else None
    if category and category not in CATEGORIES:
        return await _json_error(f"Invalid category '{category}'")
    entries = storage_list_entries(settings, project=project_param, category=category, tags=tags)
    result = _paginate_sort(entries, search=search, tags=tags, sort=sort, order=order, page=page, page_size=page_size)
    return JSONResponse(result)


async def _handle_get_entry(request: Request) -> JSONResponse:
    settings = _get_stored_settings()
    category = request.path_params.get("category", "")
    entry_id = request.path_params.get("entry_id", "")
    project = request.query_params.get("project", "")
    try:
        entry = storage_get_entry(settings, category, entry_id, project=_resolve(project))
        return JSONResponse(entry.model_dump())
    except JarMcpContextError as e:
        return await _json_error(str(e), 404 if "not found" in str(e).lower() else 400)


async def _handle_create_entry(request: Request) -> JSONResponse:
    settings = _get_stored_settings()
    body = await _json_body(request)
    try:
        meta = storage_store_entry(
            settings, category=body.get("category", ""),
            entry_id=body.get("id", ""), title=body.get("title", ""),
            content=body.get("content"), project=_resolve(body.get("project", "")),
            tags=body.get("tags"), description=body.get("description"),
            status=body.get("status"), file_ref=body.get("file_ref"),
        )
        return JSONResponse(meta.model_dump(exclude={"file"}), status_code=201)
    except JarMcpContextError as e:
        return await _json_error(str(e), 409 if "already" in str(e).lower() else 400)


async def _handle_update_entry(request: Request) -> JSONResponse:
    settings = _get_stored_settings()
    category = request.path_params.get("category", "")
    entry_id = request.path_params.get("entry_id", "")
    project = request.query_params.get("project", "")
    body = await _json_body(request)
    try:
        meta = storage_update_entry(
            settings, category, entry_id, project=_resolve(project),
            content=body.get("content"), tags=body.get("tags"),
            title=body.get("title"), description=body.get("description"),
            status=body.get("status"),
        )
        return JSONResponse(meta.model_dump(exclude={"file"}))
    except JarMcpContextError as e:
        return await _json_error(str(e), 404 if "not found" in str(e).lower() else 400)


async def _handle_delete_entry(request: Request) -> JSONResponse:
    settings = _get_stored_settings()
    category = request.path_params.get("category", "")
    entry_id = request.path_params.get("entry_id", "")
    project = request.query_params.get("project", "")
    try:
        result = storage_delete_entry(settings, category, entry_id, project=_resolve(project))
        return JSONResponse(result)
    except JarMcpContextError as e:
        return await _json_error(str(e))


async def _serve_index(request: Request) -> HTMLResponse:
    index_path = os.path.join(_STATIC_DIR, "index.html")
    try:
        with open(index_path, encoding="utf-8") as f:
            return HTMLResponse(f.read())
    except Exception:
        return HTMLResponse(
            "<html><body><h1>jar-mcp-context</h1><p>UI files not available.</p></body></html>",
            status_code=200,
        )


def register_routes(mcp: Any) -> None:
    mcp._custom_starlette_routes.extend([
        Route("/api/projects", endpoint=_handle_list_projects, methods=["GET"]),
        Route("/api/projects", endpoint=_handle_create_project, methods=["POST"]),
        Route("/api/projects/{name}", endpoint=_handle_delete_project, methods=["DELETE"]),
        Route("/api/entries", endpoint=_handle_list_entries, methods=["GET"]),
        Route("/api/entries", endpoint=_handle_create_entry, methods=["POST"]),
        Route("/api/entries/{category}/{entry_id}", endpoint=_handle_get_entry, methods=["GET"]),
        Route("/api/entries/{category}/{entry_id}", endpoint=_handle_update_entry, methods=["PUT"]),
        Route("/api/entries/{category}/{entry_id}", endpoint=_handle_delete_entry, methods=["DELETE"]),
    ])

    if os.path.isdir(_STATIC_DIR):
        mcp._custom_starlette_routes.append(
            Mount("/static", app=StaticFiles(directory=_STATIC_DIR))
        )

    mcp._custom_starlette_routes.append(
        Route("/", endpoint=_serve_index, methods=["GET"])
    )

    mcp._custom_starlette_routes.append(
        Route("/{path:path}", endpoint=_serve_index, methods=["GET"])
    )

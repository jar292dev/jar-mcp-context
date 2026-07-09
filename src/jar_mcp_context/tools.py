from __future__ import annotations

from typing import Any

from jar_mcp_context.config import Settings
from jar_mcp_context.errors import JarMcpContextError, ValidationError
from jar_mcp_context.models import ContextMatch, ContextResult
from jar_mcp_context.search import search_entries
from jar_mcp_context.storage import (
    delete_entry as _delete_entry,
    delete_project as _delete_project,
    get_entry as _get_entry,
    init_project as _init_project,
    list_entries as _list_entries,
    list_projects as _list_projects,
    store_entry as _store_entry,
    update_entry as _update_entry,
)


def tool_get_context(
    settings: Settings, topic: str, project: str | None = None,
    tags: list[str] | None = None, limit: int = 10,
) -> dict[str, Any]:
    if not topic and not tags:
        raise ValidationError("At least one of 'topic' or 'tags' is required")
    from jar_mcp_context.paths import resolve_project, namespace_path
    from jar_mcp_context.index import load_index
    resolved = resolve_project(settings, project)
    ns = namespace_path(settings, resolved)
    idx = load_index(ns)
    entries_data = idx.get("entries", {}).values()
    from jar_mcp_context.models import EntryMeta
    all_metas = [EntryMeta(**d) for d in entries_data]
    matched = search_entries(all_metas, topic=topic, tags=tags, limit=limit)
    matches = [ContextMatch(
        id=m.id, title=m.title, category=m.category,
        tags=m.tags, description=m.description, status=m.status,
    ) for m in matched]
    result = ContextResult(project=resolved, matches=matches, count=len(matches))
    return result.model_dump()


def tool_list_entries(
    settings: Settings, project: str | None = None,
    category: str | None = None, tags: list[str] | None = None,
) -> list[dict[str, Any]]:
    metas = _list_entries(settings, project=project, category=category, tags=tags)
    return [m.model_dump(exclude={"file"}) for m in metas]


def tool_get_entry(settings: Settings, category: str, entry_id: str, project: str | None = None) -> dict[str, Any]:
    entry = _get_entry(settings, category, entry_id, project=project)
    return entry.model_dump()


def tool_store_entry(
    settings: Settings, category: str, entry_id: str, title: str,
    content: str | None = None, project: str | None = None,
    tags: list[str] | None = None, description: str | None = None,
    status: str | None = None, file_ref: str | None = None,
) -> dict[str, Any]:
    meta = _store_entry(
        settings, category, entry_id, title,
        content=content, project=project, tags=tags,
        description=description, status=status, file_ref=file_ref,
    )
    return meta.model_dump(exclude={"file"})


def tool_update_entry(
    settings: Settings, category: str, entry_id: str,
    project: str | None = None, content: str | None = None,
    tags: list[str] | None = None, title: str | None = None,
    description: str | None = None, status: str | None = None,
) -> dict[str, Any]:
    meta = _update_entry(
        settings, category, entry_id, project=project,
        content=content, tags=tags, title=title,
        description=description, status=status,
    )
    return meta.model_dump(exclude={"file"})


def tool_delete_entry(settings: Settings, category: str, entry_id: str, project: str | None = None) -> dict[str, Any]:
    return _delete_entry(settings, category, entry_id, project=project)


def tool_init_project(settings: Settings, name: str, description: str | None = None) -> dict[str, Any]:
    meta = _init_project(settings, name, description=description)
    return meta.model_dump()


def tool_list_projects(settings: Settings) -> list[dict[str, Any]]:
    return _list_projects(settings)


def tool_delete_project(settings: Settings, name: str, force: bool = False) -> dict[str, Any]:
    return _delete_project(settings, name, force=force)

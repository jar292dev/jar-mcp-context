from __future__ import annotations

import json
import logging
import os
import threading
from typing import Any

from jar_mcp_context.config import Settings


logger = logging.getLogger(__name__)


# Global write lock serializes all storage mutations (entry + index writes).
# This prevents PermissionError on Windows when multiple threads concurrently
# create/rename/lock files in the same directory.
_write_mutex = threading.Lock()
from jar_mcp_context.errors import (
    EntryAlreadyExists,
    EntryNotFound,
    InvalidCategory,
    ProjectAlreadyExists,
    ProjectNotEmpty,
    ProjectNotFound,
    RefFileNotFound,
    ValidationError,
)
from jar_mcp_context.index import (
    _atomic_write,
    _read_file,
    index_get_meta,
    index_remove_meta,
    index_upsert_meta,
    load_index,
    save_index,
)
from jar_mcp_context.markdown import parse_markdown, serialize_markdown
from jar_mcp_context.models import (
    Entry,
    EntryMeta,
    ProjectMeta,
    now_iso,
    validate_category,
)
from jar_mcp_context.paths import (
    CATEGORIES,
    category_path,
    entry_path,
    index_path,
    namespace_path,
    project_path,
    resolve_project,
    root_path,
)


def _ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def _write_entry_md(file_path: str, meta: EntryMeta, content: str) -> None:
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    fm = meta.model_dump(exclude={"file"})
    body = content.strip()
    text = serialize_markdown(fm, body)
    _atomic_write(file_path, text)


def _read_entry_md(file_path: str) -> tuple[dict[str, Any], str] | None:
    raw = _read_file(file_path)
    if raw is None:
        return None
    fm, body = parse_markdown(raw)
    return fm, body


def init_project(settings: Settings, name: str, description: str | None = None) -> ProjectMeta:
    pp = project_path(settings, name)
    if os.path.isdir(pp):
        raise ProjectAlreadyExists(name)
    os.makedirs(pp, exist_ok=True)
    now = now_iso()
    meta = ProjectMeta(name=name, description=description or "", created_at=now)
    _ensure_dir(pp)
    _atomic_write(os.path.join(pp, "meta.json"), meta.model_dump_json(indent=2))
    save_index(pp, {"version": 1, "entries": {}})
    for cat in CATEGORIES:
        _ensure_dir(os.path.join(pp, cat))
    return meta


def list_projects(settings: Settings) -> list[dict[str, Any]]:
    projects_dir = os.path.join(settings.home, "projects")
    if not os.path.isdir(projects_dir):
        return []
    results = []
    for name in os.listdir(projects_dir):
        mp = os.path.join(projects_dir, name, "meta.json")
        if not os.path.isfile(mp):
            continue
        try:
            raw = _read_file(mp)
            if raw:
                meta = json.loads(raw)
                idx = load_index(os.path.join(projects_dir, name))
                entries_count = len(idx.get("entries", {}))
                results.append({
                    "name": meta.get("name", name),
                    "description": meta.get("description", ""),
                    "entries_count": entries_count,
                    "created_at": meta.get("created_at", ""),
                })
        except (json.JSONDecodeError, OSError) as exc:
            logger.warning("Skipping project %r: failed to read meta.json (%s: %s)", name, type(exc).__name__, exc)
            continue
    return results


def delete_project(settings: Settings, name: str, force: bool = False) -> dict[str, Any]:
    pp = project_path(settings, name)
    if not os.path.isdir(pp):
        raise ProjectNotFound(name)
    if not force:
        idx = load_index(pp)
        count = len(idx.get("entries", {}))
        if count > 0:
            raise ProjectNotEmpty(name, count)
    import shutil
    shutil.rmtree(pp)
    return {"deleted": True, "name": name, "entries_removed": 0}


def _validate_entry(category: str, entry_id: str, title: str | None, content: str | None, file_ref: str | None) -> None:
    validate_category(category)
    if not entry_id or not entry_id.strip():
        raise ValidationError("entry_id is required")
    if category == "refs":
        if not file_ref:
            raise ValidationError("file_ref is required for refs category")
        if not os.path.isfile(file_ref):
            raise RefFileNotFound(file_ref)
    else:
        if not content:
            raise ValidationError("content is required for non-refs categories")
    if title is not None and not title.strip():
        raise ValidationError("title is required")


def _resolve(settings: Settings, project: str | None = None) -> tuple[str, str | None]:
    resolved = resolve_project(settings, project)
    ns = namespace_path(settings, resolved)
    return ns, resolved


def store_entry(
    settings: Settings, category: str, entry_id: str, title: str,
    content: str | None = None, project: str | None = None,
    tags: list[str] | None = None, description: str | None = None,
    status: str | None = None, file_ref: str | None = None,
) -> EntryMeta:
    _validate_entry(category, entry_id, title, content, file_ref)
    ns, resolved = _resolve(settings, project)
    ep = entry_path(settings, category, entry_id, resolved)
    if os.path.isfile(ep):
        raise EntryAlreadyExists(category, entry_id)
    now = now_iso()
    meta = EntryMeta(
        id=entry_id, title=title, category=category,
        tags=tags or [], description=description or "",
        status=status, file=f"{category}/{entry_id}.md",
        file_ref=file_ref, created_at=now, updated_at=now,
    )
    actual_content: str = ""
    if category == "refs":
        actual_content = f"Ref: {file_ref}\n"
    elif content is not None:
        actual_content = content
    with _write_mutex:
        _write_entry_md(ep, meta, actual_content)
        idx = load_index(ns)
        index_upsert_meta(idx, meta)
        save_index(ns, idx)
    return meta


def get_entry(settings: Settings, category: str, entry_id: str, project: str | None = None) -> Entry:
    validate_category(category)
    ns, resolved = _resolve(settings, project)
    ep = entry_path(settings, category, entry_id, resolved)
    result = _read_entry_md(ep)
    if result is None:
        raise EntryNotFound(category, entry_id)
    fm, body = result
    now = now_iso()
    file_ref = fm.get("file_ref") if category == "refs" else None
    content = body
    if category == "refs" and file_ref:
        ref_content = _read_file(file_ref)
        if ref_content is None:
            raise RefFileNotFound(file_ref)
        content = ref_content
    return Entry(
        id=fm.get("id", entry_id), title=fm.get("title", ""),
        category=fm.get("category", category), tags=fm.get("tags", []),
        description=fm.get("description", ""), status=fm.get("status"),
        content=content, file_ref=file_ref,
        created_at=fm.get("created_at", now), updated_at=fm.get("updated_at", now),
    )


def list_entries(
    settings: Settings, project: str | None = None,
    category: str | None = None, tags: list[str] | None = None,
) -> list[EntryMeta]:
    if category is not None:
        validate_category(category)
    ns, resolved = _resolve(settings, project)
    idx = load_index(ns)
    entries = idx.get("entries", {})
    results: list[EntryMeta] = []
    for eid, data in entries.items():
        if category is not None and data.get("category") != category:
            continue
        if tags:
            entry_tags = set(data.get("tags", []))
            if not entry_tags.intersection(tags):
                continue
        results.append(EntryMeta(**data))
    return results


def update_entry(
    settings: Settings, category: str, entry_id: str,
    project: str | None = None, content: str | None = None,
    tags: list[str] | None = None, title: str | None = None,
    description: str | None = None, status: str | None = None,
) -> EntryMeta:
    validate_category(category)
    ns, resolved = _resolve(settings, project)
    ep = entry_path(settings, category, entry_id, resolved)
    result = _read_entry_md(ep)
    if result is None:
        raise EntryNotFound(category, entry_id)
    fm, body = result
    now = now_iso()
    if title is not None:
        fm["title"] = title
    if description is not None:
        fm["description"] = description
    if tags is not None:
        fm["tags"] = tags
    if status is not None:
        fm["status"] = status
    fm["updated_at"] = now
    actual_content = body
    if content is not None:
        actual_content = content
    meta = EntryMeta(
        id=fm.get("id", entry_id), title=fm.get("title", ""),
        category=fm.get("category", category), tags=fm.get("tags", []),
        description=fm.get("description", ""), status=fm.get("status"),
        file=f"{category}/{entry_id}.md", file_ref=fm.get("file_ref"),
        created_at=fm.get("created_at", now), updated_at=now,
    )
    with _write_mutex:
        _write_entry_md(ep, meta, actual_content)
        idx = load_index(ns)
        index_upsert_meta(idx, meta)
        save_index(ns, idx)
    return meta


def delete_entry(settings: Settings, category: str, entry_id: str, project: str | None = None) -> dict[str, Any]:
    validate_category(category)
    ns, resolved = _resolve(settings, project)
    ep = entry_path(settings, category, entry_id, resolved)
    if not os.path.isfile(ep):
        return {"deleted": False, "id": entry_id, "category": category, "reason": "not_found"}
    with _write_mutex:
        os.remove(ep)
        idx = load_index(ns)
        removed = index_remove_meta(idx, entry_id)
        save_index(ns, idx)
    return {"deleted": True, "id": entry_id, "category": category}

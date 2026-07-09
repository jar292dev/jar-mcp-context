from __future__ import annotations

import json
import os
import tempfile
from typing import Any

from jar_mcp_context.models import EntryMeta





def _atomic_write(path: str, content: str) -> None:
    dir_path = os.path.dirname(path)
    os.makedirs(dir_path, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=dir_path, suffix=".tmp")
    try:
        os.write(fd, content.encode("utf-8"))
        os.close(fd)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _read_file(path: str) -> str | None:
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            return f.read()
    except FileNotFoundError:
        return None


def load_index(namespace_path: str) -> dict[str, Any]:
    path = os.path.join(namespace_path, "index.json")
    raw = _read_file(path)
    if raw is None:
        return {"version": 1, "entries": {}}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"version": 1, "entries": {}}


def _lock_path(namespace_path: str) -> str:
    return os.path.join(namespace_path, ".index.lock")


def save_index(namespace_path: str, index: dict[str, Any]) -> None:
    os.makedirs(namespace_path, exist_ok=True)
    content = json.dumps(index, indent=2, ensure_ascii=False)
    _atomic_write(os.path.join(namespace_path, "index.json"), content)


def index_upsert_meta(index: dict[str, Any], meta: EntryMeta) -> None:
    index.setdefault("entries", {})[meta.id] = meta.model_dump()


def index_remove_meta(index: dict[str, Any], entry_id: str) -> bool:
    entries = index.get("entries", {})
    if entry_id in entries:
        del entries[entry_id]
        return True
    return False


def index_get_meta(index: dict[str, Any], entry_id: str) -> dict | None:
    return index.get("entries", {}).get(entry_id)

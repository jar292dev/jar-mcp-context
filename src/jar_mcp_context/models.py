from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field

from jar_mcp_context.errors import ValidationError
from jar_mcp_context.paths import CATEGORIES


class EntryMeta(BaseModel):
    id: str
    title: str = ""
    category: str
    tags: list[str] = Field(default_factory=list)
    description: str = ""
    status: str | None = None
    file: str = ""
    file_ref: str | None = None
    created_at: str = ""
    updated_at: str = ""


class Entry(BaseModel):
    id: str
    title: str
    category: str
    tags: list[str] = Field(default_factory=list)
    description: str = ""
    status: str | None = None
    content: str = ""
    file_ref: str | None = None
    created_at: str = ""
    updated_at: str = ""


class ProjectMeta(BaseModel):
    name: str
    description: str = ""
    created_at: str = ""


class ContextMatch(BaseModel):
    id: str
    title: str
    category: str
    tags: list[str] = Field(default_factory=list)
    description: str = ""
    status: str | None = None


class ContextResult(BaseModel):
    project: str | None = None
    matches: list[ContextMatch] = Field(default_factory=list)
    count: int = 0
    hint: str = "Use get_entry to retrieve full content of specific entries"


class PaginatedResponse(BaseModel):
    entries: list[dict[str, Any]] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    page_size: int = 20
    total_pages: int = 1


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def validate_category(category: str) -> str:
    if category not in CATEGORIES:
        valid_str = ", ".join(sorted(CATEGORIES))
        raise ValidationError(f"Invalid category '{category}'. Valid: {valid_str}")
    return category


def entry_to_meta(entry: Entry) -> EntryMeta:
    return EntryMeta(
        id=entry.id,
        title=entry.title,
        category=entry.category,
        tags=entry.tags,
        description=entry.description,
        status=entry.status,
        file=f"{entry.category}/{entry.id}.md",
        file_ref=entry.file_ref,
        created_at=entry.created_at,
        updated_at=entry.updated_at,
    )

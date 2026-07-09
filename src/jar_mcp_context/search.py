from __future__ import annotations

from jar_mcp_context.models import EntryMeta


def match_entry(
    meta: EntryMeta,
    topic: str | None = None,
    tags: list[str] | None = None,
) -> bool:
    if not topic and not tags:
        return False
    tag_ok = False
    if tags:
        meta_tags_lower = {t.lower() for t in meta.tags}
        tag_ok = bool(meta_tags_lower.intersection(t.lower() for t in tags))
    topic_ok = False
    if topic:
        tl = topic.lower()
        topic_ok = (
            tl in meta.title.lower()
            or tl in meta.description.lower()
            or tl in meta.id.lower()
        )
    return tag_ok or topic_ok


def search_entries(
    entries: list[EntryMeta],
    topic: str | None = None,
    tags: list[str] | None = None,
    limit: int = 10,
) -> list[EntryMeta]:
    matched = [e for e in entries if match_entry(e, topic, tags)]
    matched.sort(key=lambda e: e.updated_at or "", reverse=True)
    return matched[:limit]

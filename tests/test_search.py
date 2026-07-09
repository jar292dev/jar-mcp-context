import pytest

from jar_mcp_context.models import EntryMeta
from jar_mcp_context.search import match_entry, search_entries


def _make_meta(
    entry_id: str,
    title: str = "",
    description: str = "",
    tags: list[str] | None = None,
    updated_at: str = "2026-01-01T00:00:00Z",
) -> EntryMeta:
    return EntryMeta(
        id=entry_id,
        title=title,
        category="notes",
        tags=tags or [],
        description=description,
        updated_at=updated_at,
    )


class TestMatchEntry:
    def test_match_by_topic_in_title(self) -> None:
        meta = _make_meta("1", title="quiniela schema design")
        assert match_entry(meta, topic="quiniela")

    def test_match_by_topic_in_description(self) -> None:
        meta = _make_meta("1", description="10-table schema in four layers")
        assert match_entry(meta, topic="layers")

    def test_match_case_insensitive(self) -> None:
        meta = _make_meta("1", title="Quiniela Schema Design")
        assert match_entry(meta, topic="quiniela")

    def test_match_by_tag(self) -> None:
        meta = _make_meta("1", tags=["database", "schema"])
        assert match_entry(meta, tags=["database"])

    def test_match_by_multiple_tags_or(self) -> None:
        meta = _make_meta("1", tags=["ingestion"])
        assert match_entry(meta, tags=["database", "ingestion"])

    def test_no_match(self) -> None:
        meta = _make_meta("1", title="Foo", description="Bar", tags=["a"])
        assert not match_entry(meta, topic="Quux", tags=["z"])

    def test_no_topic_no_tags(self) -> None:
        meta = _make_meta("1")
        assert not match_entry(meta)


class TestSearchEntries:
    def test_search_orders_by_updated_at(self) -> None:
        entries = [
            _make_meta("old", updated_at="2026-01-01T00:00:00Z"),
            _make_meta("new", updated_at="2026-06-01T00:00:00Z"),
        ]
        result = search_entries(entries, topic="old")
        assert len(result) == 1
        assert result[0].id == "old"

    def test_limit(self) -> None:
        entries = [_make_meta(f"e{i}", tags=["a"]) for i in range(20)]
        result = search_entries(entries, tags=["a"], limit=5)
        assert len(result) == 5

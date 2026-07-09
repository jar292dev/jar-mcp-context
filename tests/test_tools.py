from __future__ import annotations

import os
import tempfile

import pytest

from jar_mcp_context.config import Settings
from jar_mcp_context.tools import (
    tool_delete_entry,
    tool_delete_project,
    tool_get_context,
    tool_get_entry,
    tool_init_project,
    tool_list_entries,
    tool_list_projects,
    tool_store_entry,
    tool_update_entry,
)
from jar_mcp_context.errors import (
    EntryAlreadyExists,
    EntryNotFound,
    ProjectAlreadyExists,
    ProjectNotFound,
    RefFileNotFound,
    ValidationError,
)


@pytest.fixture
def settings() -> Settings:
    tmp = tempfile.mkdtemp()
    return Settings(home=tmp, host="127.0.0.1", port=9876)


def test_tool_init_project(settings: Settings) -> None:
    result = tool_init_project(settings, "myproj", "Test")
    assert result["name"] == "myproj"
    assert result["description"] == "Test"

    with pytest.raises(ProjectAlreadyExists):
        tool_init_project(settings, "myproj")


def test_tool_list_projects(settings: Settings) -> None:
    assert tool_list_projects(settings) == []
    tool_init_project(settings, "a")
    tool_init_project(settings, "b")
    assert len(tool_list_projects(settings)) == 2


def test_tool_delete_project(settings: Settings) -> None:
    tool_init_project(settings, "delme")
    r = tool_delete_project(settings, "delme", force=True)
    assert r["deleted"] is True

    with pytest.raises(ProjectNotFound):
        tool_delete_project(settings, "delme", force=True)


def test_tool_store_and_get(settings: Settings) -> None:
    r = tool_store_entry(settings, "notes", "n1", "Note 1",
                          content="body", tags=["demo"])
    assert r["id"] == "n1"
    assert r["title"] == "Note 1"

    entry = tool_get_entry(settings, "notes", "n1")
    assert entry["content"] == "body"
    assert entry["tags"] == ["demo"]


def test_tool_get_context(settings: Settings) -> None:
    tool_store_entry(settings, "notes", "schema-note", "Quiniela Schema Design",
                      content="10-table schema", tags=["database", "schema"])
    tool_store_entry(settings, "sessions", "sess1", "Session 1",
                      content="Worked on ingestion", tags=["ingestion"])

    result = tool_get_context(settings, "quiniela", tags=["database"])
    assert result["count"] >= 1
    matches = result["matches"]
    ids = [m["id"] for m in matches]
    assert "schema-note" in ids

    result2 = tool_get_context(settings, "nonexistent12345")
    assert result2["count"] == 0


def test_tool_get_context_no_params(settings: Settings) -> None:
    with pytest.raises(ValidationError):
        tool_get_context(settings, "", tags=[])


def test_tool_get_context_project(settings: Settings) -> None:
    tool_init_project(settings, "pctx")
    tool_store_entry(settings, "notes", "pn1", "Project Note",
                      content="test", tags=["proj"], project="pctx")

    result = tool_get_context(settings, "Project", project="pctx")
    assert result["project"] == "pctx"
    assert result["count"] > 0


def test_tool_list_entries(settings: Settings) -> None:
    tool_init_project(settings, "lp")
    tool_store_entry(settings, "sessions", "s1", "S1", content="x", tags=["a"], project="lp")
    tool_store_entry(settings, "notes", "n1", "N1", content="x", tags=["b"], project="lp")

    all_e = tool_list_entries(settings, project="lp")
    assert len(all_e) == 2

    notes_e = tool_list_entries(settings, project="lp", category="notes")
    assert len(notes_e) == 1

    tag_e = tool_list_entries(settings, project="lp", tags=["a"])
    assert len(tag_e) == 1


def test_tool_update_entry(settings: Settings) -> None:
    tool_store_entry(settings, "notes", "upd", "Orig", content="orig", tags=["a"])
    tool_update_entry(settings, "notes", "upd", title="Updated", tags=["b"], content="new")
    entry = tool_get_entry(settings, "notes", "upd")
    assert entry["title"] == "Updated"
    assert entry["content"] == "new"
    assert entry["tags"] == ["b"]


def test_tool_delete_entry(settings: Settings) -> None:
    tool_store_entry(settings, "notes", "del", "Del", content="x")
    r = tool_delete_entry(settings, "notes", "del")
    assert r["deleted"] is True
    with pytest.raises(EntryNotFound):
        tool_get_entry(settings, "notes", "del")


def test_tool_ref_entry(settings: Settings) -> None:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False, encoding="utf-8") as f:
        f.write("# Referenced ADR")
        ref_path = f.name
    try:
        tool_store_entry(settings, "refs", "ref1", "Ref Title",
                          file_ref=ref_path, tags=["adr"])
        entry = tool_get_entry(settings, "refs", "ref1")
        assert "# Referenced ADR" in entry["content"]
    finally:
        os.unlink(ref_path)

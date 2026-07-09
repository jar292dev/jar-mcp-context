from __future__ import annotations

import os
import tempfile
import threading

import pytest

from jar_mcp_context.config import Settings
from jar_mcp_context.errors import (
    EntryAlreadyExists,
    EntryNotFound,
    ProjectAlreadyExists,
    ProjectNotEmpty,
    ProjectNotFound,
    RefFileNotFound,
    ValidationError,
)
from jar_mcp_context.storage import (
    delete_entry,
    delete_project,
    get_entry,
    init_project,
    list_entries,
    list_projects,
    store_entry,
    update_entry,
)


def test_init_project(settings: Settings) -> None:
    meta = init_project(settings, "testproj", "A test project")
    assert meta.name == "testproj"
    assert meta.description == "A test project"
    pp = os.path.join(settings.home, "projects", "testproj")
    assert os.path.isdir(pp)
    assert os.path.isfile(os.path.join(pp, "meta.json"))
    assert os.path.isfile(os.path.join(pp, "index.json"))
    for cat in ["sessions", "tasks", "problems", "notes", "patterns", "refs"]:
        assert os.path.isdir(os.path.join(pp, cat))


def test_init_project_duplicate(settings: Settings) -> None:
    init_project(settings, "dup")
    with pytest.raises(ProjectAlreadyExists):
        init_project(settings, "dup")


def test_list_projects(settings: Settings) -> None:
    assert list_projects(settings) == []
    init_project(settings, "a")
    init_project(settings, "b")
    projects = list_projects(settings)
    assert len(projects) == 2
    names = {p["name"] for p in projects}
    assert names == {"a", "b"}


def test_delete_project(settings: Settings) -> None:
    init_project(settings, "tmp")
    result = delete_project(settings, "tmp", force=True)
    assert result["deleted"] is True
    with pytest.raises(ProjectNotFound):
        delete_project(settings, "tmp", force=True)


def test_delete_project_not_empty(settings: Settings) -> None:
    init_project(settings, "busy")
    store_entry(settings, "notes", "n1", "title", content="body", project="busy")
    with pytest.raises(ProjectNotEmpty):
        delete_project(settings, "busy", force=False)
    result = delete_project(settings, "busy", force=True)
    assert result["deleted"] is True


def test_store_and_get_entry(settings: Settings) -> None:
    meta = store_entry(settings, "notes", "test1", "Test Entry",
                        content="Hello world", tags=["demo"], description="A test")
    assert meta.id == "test1"
    assert meta.title == "Test Entry"

    entry = get_entry(settings, "notes", "test1")
    assert entry.content == "Hello world"
    assert entry.tags == ["demo"]


def test_store_entry_duplicate(settings: Settings) -> None:
    store_entry(settings, "notes", "dup", "dup", content="x")
    with pytest.raises(EntryAlreadyExists):
        store_entry(settings, "notes", "dup", "dup", content="x")


def test_get_entry_not_found(settings: Settings) -> None:
    with pytest.raises(EntryNotFound):
        get_entry(settings, "notes", "nonexistent")


def test_store_entry_invalid_category(settings: Settings) -> None:
    with pytest.raises(ValidationError):
        store_entry(settings, "invalidcat", "x", "x", content="x")


def test_update_entry(settings: Settings) -> None:
    store_entry(settings, "notes", "upd", "Original", content="orig", tags=["a"])
    updated = update_entry(settings, "notes", "upd", title="Updated", tags=["b"], content="new body")
    assert updated.title == "Updated"
    assert updated.tags == ["b"]

    entry = get_entry(settings, "notes", "upd")
    assert entry.content == "new body"
    assert entry.title == "Updated"


def test_delete_entry(settings: Settings) -> None:
    store_entry(settings, "notes", "del", "Del", content="x")
    result = delete_entry(settings, "notes", "del")
    assert result["deleted"] is True

    result2 = delete_entry(settings, "notes", "del")
    assert result2["deleted"] is False

    with pytest.raises(EntryNotFound):
        get_entry(settings, "notes", "del")


def test_list_entries(settings: Settings) -> None:
    init_project(settings, "lp")
    store_entry(settings, "sessions", "s1", "S1", content="x", tags=["a"], project="lp")
    store_entry(settings, "notes", "n1", "N1", content="x", tags=["b"], project="lp")
    store_entry(settings, "tasks", "t1", "T1", content="x", tags=["a", "c"], project="lp")

    all_entries = list_entries(settings, project="lp")
    assert len(all_entries) == 3

    notes = list_entries(settings, project="lp", category="notes")
    assert len(notes) == 1

    tagged = list_entries(settings, project="lp", tags=["a"])
    assert len(tagged) == 2


def test_global_namespace(settings: Settings) -> None:
    meta = store_entry(settings, "notes", "glob", "Global", content="hello", tags=["shared"])
    assert meta.id == "glob"

    entry = get_entry(settings, "notes", "glob")
    assert entry.content == "hello"


def test_ref_entry(settings: Settings) -> None:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False, encoding="utf-8") as f:
        f.write("# Real ADR content")
        ref_path = f.name
    try:
        store_entry(settings, "refs", "ref1", "Ref Title",
                     file_ref=ref_path, tags=["adr"])
        entry = get_entry(settings, "refs", "ref1")
        assert entry.file_ref == ref_path
        assert "# Real ADR content" in entry.content
    finally:
        os.unlink(ref_path)


def test_ref_file_not_found(settings: Settings) -> None:
    with pytest.raises(RefFileNotFound):
        store_entry(settings, "refs", "badref", "Bad", file_ref="C:/nonexistent/file.md")


def test_store_entry_no_content(settings: Settings) -> None:
    with pytest.raises(ValidationError):
        store_entry(settings, "notes", "nocontent", "No", content=None)


def test_store_ref_with_content_ignored(settings: Settings) -> None:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False, encoding="utf-8") as f:
        f.write("# ADR")
        ref_path = f.name
    try:
        meta = store_entry(settings, "refs", "refign", "Ref",
                            content="should be ignored", file_ref=ref_path)
        assert meta.file_ref == ref_path
        entry = get_entry(settings, "refs", "refign")
        assert "# ADR" in entry.content
    finally:
        os.unlink(ref_path)

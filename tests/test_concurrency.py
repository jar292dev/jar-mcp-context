from __future__ import annotations

import threading

import pytest

from jar_mcp_context.config import Settings
from jar_mcp_context.storage import store_entry, get_entry


def test_concurrent_writes_different_entries(settings: Settings) -> None:
    errors: list[Exception] = []

    def writer(n: int) -> None:
        try:
            store_entry(settings, "notes", f"concurrent-{n}", f"Concurrent {n}",
                        content=f"Body {n}", tags=["test"])
        except Exception as e:
            errors.append(e)

    threads = [threading.Thread(target=writer, args=(i,)) for i in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(errors) == 0
    for i in range(10):
        entry = get_entry(settings, "notes", f"concurrent-{i}")
        assert f"Body {i}" in entry.content


def test_concurrent_write_same_entry(settings: Settings) -> None:
    store_entry(settings, "notes", "same", "Original", content="original")

    errors: list[Exception] = []

    def writer(content: str) -> None:
        try:
            from jar_mcp_context.storage import update_entry
            update_entry(settings, "notes", "same", content=content)
        except Exception as e:
            errors.append(e)

    threads = [threading.Thread(target=writer, args=(f"update-{i}",)) for i in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(errors) == 0

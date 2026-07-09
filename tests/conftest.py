from __future__ import annotations

import os
import tempfile

import pytest

from jar_mcp_context.config import Settings


@pytest.fixture
def tmp_home() -> str:
    with tempfile.TemporaryDirectory() as d:
        yield d


@pytest.fixture
def settings(tmp_home: str) -> Settings:
    return Settings(home=tmp_home, host="127.0.0.1", port=9876)

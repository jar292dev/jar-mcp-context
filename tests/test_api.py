from __future__ import annotations

from starlette.routing import Mount, Route


def test_register_routes_adds_api_endpoints() -> None:
    from jar_mcp_context.config import Settings
    from jar_mcp_context.server import _set_settings, create_server
    _set_settings(Settings(home="", host="127.0.0.1", port=9876))

    mcp = create_server()
    routes = mcp._custom_starlette_routes

    paths = [r.path for r in routes if isinstance(r, Route)]
    assert "/api/projects" in paths
    assert "/api/entries" in paths
    assert "/" in paths

    entries_detail = [r for r in routes if isinstance(r, Route) and "{category}" in getattr(r, "path", "")]
    assert len(entries_detail) >= 3  # GET, PUT, DELETE

    mounts = [isinstance(r, Mount) for r in routes]
    assert any(mounts)

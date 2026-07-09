from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from jar_mcp_context.config import Settings
from jar_mcp_context.errors import JarMcpContextError

_settings: Settings | None = None


def _get_stored_settings() -> Settings:
    global _settings
    if _settings is None:
        from jar_mcp_context.config import load_settings
        _settings = load_settings()
    return _settings


def _set_settings(s: Settings) -> None:
    global _settings
    _settings = s


def create_server() -> FastMCP:
    settings = _get_stored_settings()

    mcp = FastMCP(
        "jar-mcp-context",
        host=settings.host,
        port=settings.port,
    )

    @mcp.tool()
    def get_context(
        topic: str,
        project: str | None = None,
        tags: list[str] | None = None,
        limit: int = 10,
    ) -> dict:
        """Get relevant context entries for starting a session.

        Returns metadata + summaries only, never full content.
        Use get_entry to retrieve complete entries.

        Args:
            topic: Topic to search for (matched against title, description, id)
            project: Optional project namespace. If omitted, derived from cwd
            tags: Optional filter by tags (OR match)
            limit: Maximum results (default 10)
        """
        from jar_mcp_context.tools import tool_get_context
        s = _get_stored_settings()
        return tool_get_context(s, topic, project=project, tags=tags, limit=limit)

    @mcp.tool()
    def list_entries(
        project: str | None = None,
        category: str | None = None,
        tags: list[str] | None = None,
    ) -> list:
        """List entries with metadata. No content returned.

        Args:
            project: Optional project namespace. If omitted, derived from cwd
            category: Optional category filter (sessions, tasks, problems, notes, patterns, refs)
            tags: Optional tag filter (OR match)
        """
        from jar_mcp_context.tools import tool_list_entries
        s = _get_stored_settings()
        return tool_list_entries(s, project=project, category=category, tags=tags)

    @mcp.tool()
    def get_entry(
        category: str,
        entry_id: str,
        project: str | None = None,
    ) -> dict:
        """Get full content of a specific entry.

        For 'refs' category: reads the referenced file from disk.
        For other categories: reads the stored markdown content.

        Args:
            category: Entry category (sessions, tasks, problems, notes, patterns, refs)
            entry_id: Unique identifier for the entry
            project: Optional project namespace. If omitted, derived from cwd
        """
        from jar_mcp_context.tools import tool_get_entry
        s = _get_stored_settings()
        return tool_get_entry(s, category, entry_id, project=project)

    @mcp.tool()
    def store_entry(
        category: str,
        entry_id: str,
        title: str,
        content: str | None = None,
        project: str | None = None,
        tags: list[str] | None = None,
        description: str | None = None,
        status: str | None = None,
        file_ref: str | None = None,
    ) -> dict:
        """Store a new context entry.

        For 'refs' entries: file_ref is required (absolute path to repo artifact),
        content is ignored.
        For other categories: content is required, file_ref is ignored.

        Args:
            category: Entry category
            entry_id: Unique identifier
            title: Human-readable title
            content: Body content (required for non-refs, ignored for refs)
            project: Optional project namespace
            tags: Optional list of tags
            description: Short summary for get_context results
            status: Status (e.g. open, done, blocked for tasks/sessions)
            file_ref: Absolute path to repo file (required for refs category)
        """
        from jar_mcp_context.tools import tool_store_entry
        s = _get_stored_settings()
        return tool_store_entry(
            s, category, entry_id, title,
            content=content, project=project, tags=tags,
            description=description, status=status, file_ref=file_ref,
        )

    @mcp.tool()
    def update_entry(
        category: str,
        entry_id: str,
        project: str | None = None,
        content: str | None = None,
        tags: list[str] | None = None,
        title: str | None = None,
        description: str | None = None,
        status: str | None = None,
    ) -> dict:
        """Update an existing entry. Only provided fields are modified.

        Args:
            category: Entry category
            entry_id: Unique identifier
            project: Optional project namespace
            content: New body content
            tags: New tags list (replaces existing)
            title: New title
            description: New description
            status: New status
        """
        from jar_mcp_context.tools import tool_update_entry
        s = _get_stored_settings()
        return tool_update_entry(
            s, category, entry_id, project=project,
            content=content, tags=tags, title=title,
            description=description, status=status,
        )

    @mcp.tool()
    def delete_entry(
        category: str,
        entry_id: str,
        project: str | None = None,
    ) -> dict:
        """Delete an entry. Idempotent — returns deleted=false if not found.

        Args:
            category: Entry category
            entry_id: Unique identifier
            project: Optional project namespace
        """
        from jar_mcp_context.tools import tool_delete_entry
        s = _get_stored_settings()
        return tool_delete_entry(s, category, entry_id, project=project)

    @mcp.tool()
    def init_project(
        name: str,
        description: str | None = None,
    ) -> dict:
        """Initialize a new project namespace.

        Creates the directory structure and metadata.

        Args:
            name: Project name (used as directory name and for cwd-based auto-detection)
            description: Optional description
        """
        from jar_mcp_context.tools import tool_init_project
        s = _get_stored_settings()
        return tool_init_project(s, name, description=description)

    @mcp.tool()
    def list_projects() -> list:
        """List all registered projects with metadata."""
        from jar_mcp_context.tools import tool_list_projects
        s = _get_stored_settings()
        return tool_list_projects(s)

    @mcp.tool()
    def delete_project(
        name: str,
        force: bool = False,
    ) -> dict:
        """Delete a project namespace.

        Args:
            name: Project name to delete
            force: If False, fails when project has entries. If True, deletes everything.
        """
        from jar_mcp_context.tools import tool_delete_project
        s = _get_stored_settings()
        return tool_delete_project(s, name, force=force)

    from jar_mcp_context.api import register_routes
    register_routes(mcp)

    return mcp

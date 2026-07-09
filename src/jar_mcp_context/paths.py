import os

from jar_mcp_context.config import Settings
from jar_mcp_context.errors import ProjectNotFound

CATEGORIES = frozenset({"sessions", "tasks", "problems", "notes", "patterns", "refs"})


def root_path(settings: Settings) -> str:
    return settings.home


def project_path(settings: Settings, name: str) -> str:
    return os.path.join(settings.home, "projects", name)


def namespace_path(settings: Settings, project: str | None = None) -> str:
    if project is not None:
        return project_path(settings, project)
    return os.path.join(settings.home, "global")


def category_path(settings: Settings, category: str, project: str | None = None) -> str:
    ns = namespace_path(settings, project)
    return os.path.join(ns, category)


def entry_path(settings: Settings, category: str, entry_id: str, project: str | None = None) -> str:
    cat_dir = category_path(settings, category, project)
    return os.path.join(cat_dir, f"{entry_id}.md")


def index_path(settings: Settings, project: str | None = None) -> str:
    ns = namespace_path(settings, project)
    return os.path.join(ns, "index.json")


def lock_path(settings: Settings, project: str | None = None) -> str:
    ns = namespace_path(settings, project)
    return os.path.join(ns, ".index.lock")


def meta_path(settings: Settings, project: str) -> str:
    return os.path.join(project_path(settings, project), "meta.json")


def resolve_project(settings: Settings, project: str | None = None) -> str | None:
    if project is not None:
        pp = project_path(settings, project)
        if not os.path.isdir(pp):
            raise ProjectNotFound(project)
        return project
    cwd = os.path.basename(os.getcwd())
    if cwd:
        pp = project_path(settings, cwd)
        if os.path.isdir(pp):
            return cwd
    return None

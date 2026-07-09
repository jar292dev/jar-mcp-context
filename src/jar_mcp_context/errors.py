class JarMcpContextError(Exception):
    """Base error for all jar-mcp-context operations."""


class ProjectNotFound(JarMcpContextError):
    def __init__(self, name: str) -> None:
        super().__init__(f"Project '{name}' not found")
        self.project_name = name


class ProjectAlreadyExists(JarMcpContextError):
    def __init__(self, name: str) -> None:
        super().__init__(f"Project '{name}' already exists")
        self.project_name = name


class ProjectNotEmpty(JarMcpContextError):
    def __init__(self, name: str, count: int) -> None:
        super().__init__(f"Project '{name}' is not empty ({count} entries). Use force=True to delete")
        self.project_name = name
        self.entry_count = count


class EntryNotFound(JarMcpContextError):
    def __init__(self, category: str, entry_id: str) -> None:
        super().__init__(f"Entry '{entry_id}' not found in category '{category}'")
        self.category = category
        self.entry_id = entry_id


class EntryAlreadyExists(JarMcpContextError):
    def __init__(self, category: str, entry_id: str) -> None:
        super().__init__(f"Entry '{entry_id}' already exists in category '{category}'")
        self.category = category
        self.entry_id = entry_id


class RefFileNotFound(JarMcpContextError):
    def __init__(self, file_ref: str) -> None:
        super().__init__(f"Referenced file not found: '{file_ref}'")
        self.file_ref = file_ref


class InvalidCategory(JarMcpContextError):
    def __init__(self, category: str, valid: set[str]) -> None:
        super().__init__(f"Invalid category '{category}'. Valid: {', '.join(sorted(valid))}")
        self.category = category
        self.valid_categories = valid


class ValidationError(JarMcpContextError):
    def __init__(self, message: str) -> None:
        super().__init__(message)

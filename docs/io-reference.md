# I/O Reference

## `get_context`

Get relevant context entries for starting a session. Returns metadata only — never full content.

### Parameters

| Param | Type | Required | Default | Description |
|---|---|---|---|---|
| `topic` | `string` | yes | — | Search term matched against title, description, and id (case-insensitive substring) |
| `project` | `string` | no | from cwd | Project namespace |
| `tags` | `array[string]` | no | `[]` | Filter by tags (OR logic) |
| `limit` | `integer` | no | `10` | Max results |

### Output

```json
{
  "project": "futbolbigdata",
  "matches": [
    {
      "id": "session-2026-07-08",
      "title": "Session ingestion quiniela",
      "category": "sessions",
      "tags": ["ingestion", "celery"],
      "description": "Resolved RabbitMQ timeout issue",
      "status": "open"
    },
    {
      "id": "ADR-0050",
      "title": "Quiniela schema design",
      "category": "refs",
      "tags": ["database", "schema"],
      "description": "10-table schema across four layers",
      "status": null
    }
  ],
  "count": 2,
  "hint": "Use get_entry to retrieve full content of specific entries"
}
```

### Errors

- `ValidationError`: neither topic nor tags provided

---

## `list_entries`

List entries with metadata. Supports filtering.

### Parameters

| Param | Type | Required | Default | Description |
|---|---|---|---|---|
| `project` | `string` | no | from cwd | Project namespace |
| `category` | `string` | no | all | Filter by category |
| `tags` | `array[string]` | no | `[]` | Filter by tags (OR) |

### Output

```json
[
  {
    "id": "session-2026-07-08",
    "title": "Session ingestion quiniela",
    "category": "sessions",
    "tags": ["ingestion"],
    "description": "Resolved RabbitMQ timeout issue",
    "status": "open",
    "updated_at": "2026-07-08T12:00:00Z"
  }
]
```

---

## `get_entry`

Get full content of a specific entry.

### Parameters

| Param | Type | Required | Description |
|---|---|---|---|
| `category` | `string` | yes | Category name |
| `entry_id` | `string` | yes | Entry identifier |
| `project` | `string` | no | Project namespace |

### Output (non-refs)

```json
{
  "id": "session-2026-07-08",
  "title": "Session ingestion quiniela",
  "category": "sessions",
  "tags": ["ingestion"],
  "description": "Resolved RabbitMQ timeout",
  "status": "open",
  "content": "## What was done\n- Fixed celery timeout\n- Added retry logic",
  "file_ref": null,
  "created_at": "2026-07-08T10:00:00Z",
  "updated_at": "2026-07-08T12:00:00Z"
}
```

### Output (refs)

```json
{
  "id": "ADR-0050",
  "title": "Quiniela schema design",
  "category": "refs",
  "tags": ["database"],
  "description": "10-table schema",
  "status": null,
  "content": "# ADR-0050: Quiniela Schema Design\n\nFull content read from the referenced repo file...",
  "file_ref": "/home/jar/projects/futbolbigdata/docs/ADR-0050-quiniela-schema.md",
  "created_at": "2026-07-08T10:00:00Z",
  "updated_at": "2026-07-08T12:00:00Z"
}
```

### Errors

- `EntryNotFound`: entry does not exist
- `RefFileNotFound`: referenced file in refs entry no longer exists on disk
- `InvalidCategory`: unknown category

---

## `store_entry`

Store a new entry.

### Parameters

| Param | Type | Required | Default | Notes |
|---|---|---|---|---|
| `category` | `string` | yes | — | One of the valid categories |
| `entry_id` | `string` | yes | — | Must be unique within category |
| `title` | `string` | yes | — | Human-readable title |
| `content` | `string` | see notes | — | Required for non-refs; ignored for refs |
| `project` | `string` | no | from cwd | Project namespace |
| `tags` | `array[string]` | no | `[]` | Tags for search/filter |
| `description` | `string` | no | `""` | Short summary for get_context |
| `status` | `string` | no | null | Status (open/done/blocked for tasks) |
| `file_ref` | `string` | see notes | null | Required for refs (absolute path to repo file) |

### Output

```json
{
  "id": "session-2026-07-08",
  "title": "Session ingestion quiniela",
  "category": "sessions",
  "tags": ["ingestion"],
  "description": "",
  "status": null,
  "created_at": "2026-07-08T10:00:00Z",
  "updated_at": "2026-07-08T10:00:00Z"
}
```

### Errors

- `EntryAlreadyExists`: entry with same id and category already exists
- `RefFileNotFound`: file_ref path does not exist
- `ValidationError`: required params missing or invalid

---

## `update_entry`

Update fields of an existing entry. Only provided fields are modified.

### Parameters

Same as `store_entry` except `entry_id` and `category` are required, and all other params are optional.

### Output

Same as `store_entry` output.

### Errors

- `EntryNotFound`: entry does not exist
- `InvalidCategory`: unknown category

---

## `delete_entry`

Delete an entry. Idempotent.

### Parameters

| Param | Type | Required |
|---|---|---|
| `category` | `string` | yes |
| `entry_id` | `string` | yes |
| `project` | `string` | no |

### Output

```json
{ "deleted": true, "id": "session-2026-07-08", "category": "sessions" }
```

If entry does not exist:

```json
{ "deleted": false, "id": "session-2026-07-08", "category": "sessions", "reason": "not_found" }
```

---

## `init_project`

Create a new project namespace.

### Parameters

| Param | Type | Required | Default |
|---|---|---|---|
| `name` | `string` | yes | — |
| `description` | `string` | no | `""` |

### Output

```json
{
  "name": "futbolbigdata",
  "description": "Football analytics platform",
  "created_at": "2026-07-08T10:00:00Z"
}
```

### Errors

- `ProjectAlreadyExists`

---

## `list_projects`

List all registered projects.

### Parameters

None.

### Output

```json
[
  {
    "name": "futbolbigdata",
    "description": "Football analytics platform",
    "entries_count": 42,
    "created_at": "2026-07-08T10:00:00Z"
  }
]
```

---

## `delete_project`

Delete a project namespace.

### Parameters

| Param | Type | Required | Default | Description |
|---|---|---|---|---|
| `name` | `string` | yes | — | Project name |
| `force` | `bool` | no | `false` | Delete non-empty project |

### Output

```json
{ "deleted": true, "name": "futbolbigdata", "entries_removed": 42 }
```

### Errors

- `ProjectNotFound`: project does not exist
- `ProjectNotEmpty`: project has entries and force=false

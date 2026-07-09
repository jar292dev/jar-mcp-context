from __future__ import annotations

from typing import Any

import yaml


def parse_markdown(text: str) -> tuple[dict[str, Any], str]:
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return {}, text

    end = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break

    if end == -1:
        return {}, text

    fm_lines = lines[1:end]
    body = "\n".join(lines[end + 1:])

    try:
        fm = yaml.safe_load("\n".join(fm_lines)) or {}
        if not isinstance(fm, dict):
            fm = {}
    except yaml.YAMLError:
        fm = {}

    return fm, body.strip()


def serialize_markdown(frontmatter: dict[str, Any], body: str) -> str:
    fm_yaml = yaml.dump(frontmatter, default_flow_style=False, allow_unicode=True, sort_keys=False).strip()
    parts = ["---", fm_yaml, "---"]
    if body.strip():
        parts.append("")
        parts.append(body.strip())
    parts.append("")
    return "\n".join(parts)

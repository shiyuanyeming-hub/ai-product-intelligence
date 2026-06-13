"""Local configuration persistence helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Mapping


ENV_KEY_ORDER = (
    "API_PROVIDER",
    "API_KEY",
    "API_MODEL",
    "API_BASE_URL",
    "GITHUB_TOKEN",
)


def write_env_settings(path: str | Path, settings: Mapping[str, str]) -> None:
    """Create or update a .env file while preserving unrelated lines."""
    env_path = Path(path)
    existing_lines = (
        env_path.read_text(encoding="utf-8").splitlines()
        if env_path.exists()
        else []
    )
    normalized_settings = {
        key: _format_env_value(settings[key])
        for key in ENV_KEY_ORDER
        if key in settings
    }
    seen: set[str] = set()
    output_lines: list[str] = []

    for line in existing_lines:
        key = _extract_env_key(line)
        if key in normalized_settings:
            output_lines.append(f"{key}={normalized_settings[key]}")
            seen.add(key)
        else:
            output_lines.append(line)

    for key in ENV_KEY_ORDER:
        if key in normalized_settings and key not in seen:
            output_lines.append(f"{key}={normalized_settings[key]}")

    env_path.write_text("\n".join(output_lines).rstrip() + "\n", encoding="utf-8")


def _extract_env_key(line: str) -> str:
    stripped = line.strip()
    if not stripped or stripped.startswith("#") or "=" not in stripped:
        return ""
    key, _value = stripped.split("=", 1)
    return key.strip()


def _format_env_value(value: str) -> str:
    cleaned = str(value or "").replace("\n", "").strip()
    if not cleaned:
        return ""
    if any(character.isspace() for character in cleaned) or "#" in cleaned:
        escaped = cleaned.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return cleaned

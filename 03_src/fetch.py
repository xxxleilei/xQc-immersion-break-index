from __future__ import annotations

import json
from pathlib import Path


def load_chat_export(path: str | Path) -> dict:
    """
    Load and validate a TwitchDownloader chat JSON export.

    Acquisition itself is performed outside this project with TwitchDownloader.
    This function is the single ingestion point used by the analysis pipeline.
    """
    source_path = Path(path)
    with source_path.open(encoding="utf-8") as handle:
        payload = json.load(handle)

    if not isinstance(payload, dict):
        raise ValueError(f"{source_path.name} is not a TwitchDownloader JSON object.")

    comments = payload.get("comments")
    if not isinstance(comments, list) or not comments:
        raise ValueError(f"{source_path.name} does not contain chat comments.")

    required_fields = {"message", "created_at"}
    missing_fields = required_fields.difference(comments[0])
    if missing_fields:
        missing = ", ".join(sorted(missing_fields))
        raise ValueError(
            f"{source_path.name} is missing required comment fields: {missing}"
        )

    return payload

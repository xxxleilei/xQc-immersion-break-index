from __future__ import annotations

import json
import re
from pathlib import Path

from fetch import load_chat_export
from metrics import extract_chat_df
from run_pipeline import infer_content_type


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "01_data" / "raw"
OUTPUT_PATH = ROOT / "work" / "validation" / "detector_strata.json"
NAME_TOKEN_PATTERN = re.compile(
    r"\b(?:jean|paul|jp|pierre|felix|xqc)\b",
    re.IGNORECASE,
)


def main() -> None:
    counts = {
        "messages": 0,
        "character": 0,
        "streamer": 0,
        "both": 0,
        "hard_neither": 0,
        "candidate_messages": 0,
    }

    for path in sorted(RAW_DIR.glob("*.json")):
        payload = load_chat_export(path)
        video = payload.get("video")
        video = video if isinstance(video, dict) else {}
        if infer_content_type(str(video.get("title", "") or "")) != "nopixel":
            continue

        chat = extract_chat_df(payload)
        name_counts = chat["name_type"].value_counts()
        character = int(name_counts.get("character", 0))
        streamer = int(name_counts.get("streamer", 0))
        both = int(name_counts.get("both", 0))
        has_token = chat["text"].str.contains(
            NAME_TOKEN_PATTERN,
            regex=True,
            na=False,
        )
        hard_neither = int(
            ((chat["name_type"] == "neither") & has_token).sum()
        )

        counts["messages"] += len(chat)
        counts["character"] += character
        counts["streamer"] += streamer
        counts["both"] += both
        counts["hard_neither"] += hard_neither
        counts["candidate_messages"] += (
            character + streamer + both + hard_neither
        )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(counts, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(counts, ensure_ascii=False, indent=2))
    print(f"Saved {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

from __future__ import annotations

import json
import re
from pathlib import Path

from fetch import load_chat_export
from metrics import extract_chat_df
from run_pipeline import infer_content_type
from window_selector import select_representative_window

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "01_data" / "raw"
OUTPUT = ROOT / "01_data" / "sample" / "chat_autopsy_samples.json"
URL_PATTERN = re.compile(r"https?://\S+")
HANDLE_PATTERN = re.compile(r"@\w+")
SYSTEM_PREFIX_PATTERN = re.compile(r"^\S+\s+(?=(?:subscribed|is gifting|has been following|gifted))", re.I)
BLOCKED_PATTERN = re.compile(r"\b(?:pussy|fuck|shit|bitch|asshole|cunt|dick|cock|slur|nigger|fag|rape|suicide)\b", re.I)


def clean_text(value: object) -> str:
    text = " ".join(str(value or "").split())
    text = URL_PATTERN.sub("[link]", text)
    text = HANDLE_PATTERN.sub("@user", text)
    return SYSTEM_PREFIX_PATTERN.sub("user ", text)


def add_rows(rows: list[dict], date: str, content_type: str, frame, mask, tag: str, limit: int = 2) -> None:
    subset = frame.loc[mask & ~frame["is_automated"]].head(limit)
    for _, row in subset.iterrows():
        text = clean_text(row["text"])
        if BLOCKED_PATTERN.search(text):
            continue
        rows.append({
            "stream_date": date,
            "content_type": content_type,
            "tag": tag,
            "created_at": row.name.isoformat(),
            "text": text,
        })


def main() -> None:
    rows: list[dict] = []
    for path in sorted(RAW_DIR.glob("*.json")):
        payload = load_chat_export(path)
        video = payload.get("video") if isinstance(payload.get("video"), dict) else {}
        content_type = infer_content_type(str(video.get("title", "") or ""))
        if content_type not in {"nopixel", "gta6"}:
            continue
        chat = extract_chat_df(payload)
        date = re.search(r"\d{4}-\d{2}-\d{2}", path.stem).group(0)
        if content_type == "nopixel":
            window = select_representative_window(chat)["window_df"]
            add_rows(rows, date, content_type, window, window["name_type"].eq("character"), "character")
            add_rows(rows, date, content_type, window, window["name_type"].eq("streamer"), "streamer")
            add_rows(rows, date, content_type, window, window["name_type"].eq("both"), "both")
            add_rows(rows, date, content_type, window, window["name_type"].eq("neither") & ~window["is_automated"], "neutral", 1)
        else:
            add_rows(rows, date, content_type, chat, chat["gta6_protagonist_mention"], "protagonist")
            add_rows(rows, date, content_type, chat, chat["gta6_title_mention"], "title")
            add_rows(rows, date, content_type, chat, chat["name_type"].eq("streamer"), "streamer")
            add_rows(rows, date, content_type, chat, chat["name_type"].eq("neither") & ~chat["is_automated"], "neutral", 1)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps({"messages": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(rows)} anonymized messages to {OUTPUT}")


if __name__ == "__main__":
    main()

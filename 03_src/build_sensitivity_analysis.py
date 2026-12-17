from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

from fetch import load_chat_export
from metrics import extract_chat_df, calculate_ibi
from name_detector import URL_PATTERN, is_automated_event
from run_pipeline import infer_content_type

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "01_data" / "raw"
OUTPUT = ROOT / "01_data" / "ibi_sensitivity.csv"
SUMMARY = ROOT / "01_data" / "sensitivity_summary.json"

CORE_CHARACTER = re.compile(r"\b(?:jean(?:\s+fucking)?\s+paul|pierre\s+paul)\b", re.I)
CORE_STREAMER = re.compile(r"(?<!\@)\b(?:xqc)(?!L|W|7|\w)\b", re.I)


def main() -> None:
    rows = []
    for path in sorted(RAW_DIR.glob("*.json")):
        payload = load_chat_export(path)
        video = payload.get("video") if isinstance(payload.get("video"), dict) else {}
        if infer_content_type(str(video.get("title", "") or "")) != "nopixel":
            continue

        chat = extract_chat_df(payload)
        date = pd.Timestamp(re.search(r"\d{4}-\d{2}-\d{2}", path.stem).group(0))
        counts = chat["name_type"].value_counts()
        character = int(counts.get("character", 0))
        streamer = int(counts.get("streamer", 0))
        both = int(counts.get("both", 0))

        cleaned = chat["text"].fillna("").map(lambda value: URL_PATTERN.sub(" ", value))
        automated = chat["text"].map(is_automated_event)
        core_char = cleaned.str.contains(CORE_CHARACTER) & ~automated
        core_streamer = cleaned.str.contains(CORE_STREAMER) & ~automated
        core_char_only = int((core_char & ~core_streamer).sum())
        core_streamer_only = int((core_streamer & ~core_char).sum())

        rows.append({
            "stream_date": date,
            "main_ibi": calculate_ibi(character, streamer),
            "both_as_character": calculate_ibi(character + both, streamer),
            "both_as_streamer": calculate_ibi(character, streamer + both),
            "core_names_only": calculate_ibi(core_char_only, core_streamer_only),
            "character_mentions": character,
            "streamer_mentions": streamer,
            "both_mentions": both,
        })

    frame = pd.DataFrame(rows).sort_values("stream_date")
    frame.to_csv(OUTPUT, index=False, encoding="utf-8-sig")

    variants = ["both_as_character", "both_as_streamer", "core_names_only"]
    main_rank = frame["main_ibi"].rank()
    summary = {
        "streams": len(frame),
        "variants": {},
    }
    for column in variants:
        variant_rank = frame[column].rank()
        summary["variants"][column] = {
            "spearman_rank_correlation": round(float(main_rank.corr(variant_rank)), 4),
            "max_rank_shift": int((main_rank - variant_rank).abs().max()),
            "max_abs_ibi_difference": round(float((frame[column] - frame["main_ibi"]).abs().max()), 4),
        }
    SUMMARY.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(frame[["stream_date", "main_ibi", *variants]].to_string(index=False))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

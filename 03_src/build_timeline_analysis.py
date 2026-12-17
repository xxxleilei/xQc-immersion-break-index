from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from fetch import load_chat_export
from metrics import extract_chat_df
from name_detector import DETECTOR_VERSION
from run_pipeline import infer_content_type

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "01_data" / "raw"
SERIES_PATH = ROOT / "01_data" / "ibi_5min_series.csv"
CI_PATH = ROOT / "01_data" / "ibi_confidence_intervals.csv"
BIN_MINUTES = 5
MIN_BIN_MENTIONS = 3
BOOTSTRAP_ITERATIONS = 2000
BOOTSTRAP_SEED = 20261217


def main() -> None:
    series_rows: list[dict] = []
    ci_rows: list[dict] = []

    for path in sorted(RAW_DIR.glob("*.json")):
        payload = load_chat_export(path)
        video = payload.get("video") if isinstance(payload.get("video"), dict) else {}
        if infer_content_type(str(video.get("title", "") or "")) != "nopixel":
            continue

        chat = extract_chat_df(payload)
        date = pd.Timestamp(re.search(r"\d{4}-\d{2}-\d{2}", path.stem).group(0))

        buckets = pd.DataFrame({
            "message_count": chat.resample(f"{BIN_MINUTES}min").size(),
            "character_mentions": chat["name_type"].eq("character").resample(f"{BIN_MINUTES}min").sum(),
            "streamer_mentions": chat["name_type"].eq("streamer").resample(f"{BIN_MINUTES}min").sum(),
            "both_mentions": chat["name_type"].eq("both").resample(f"{BIN_MINUTES}min").sum(),
        }).fillna(0).astype(int)
        buckets["valid_mentions"] = buckets["character_mentions"] + buckets["streamer_mentions"]
        buckets["ibi_score"] = np.where(
            buckets["valid_mentions"] >= MIN_BIN_MENTIONS,
            buckets["streamer_mentions"] / buckets["valid_mentions"],
            np.nan,
        )

        for start, row in buckets.iterrows():
            series_rows.append({
                "stream_date": date,
                "bin_start_utc": start,
                "bin_end_utc": start + pd.Timedelta(minutes=BIN_MINUTES),
                "message_count": int(row["message_count"]),
                "character_mentions": int(row["character_mentions"]),
                "streamer_mentions": int(row["streamer_mentions"]),
                "both_mentions": int(row["both_mentions"]),
                "valid_mentions": int(row["valid_mentions"]),
                "ibi_score": row["ibi_score"],
                "has_enough_mentions": bool(row["valid_mentions"] >= MIN_BIN_MENTIONS),
            })

        char = buckets["character_mentions"].to_numpy()
        streamer = buckets["streamer_mentions"].to_numpy()
        bin_count = len(buckets)
        rng = np.random.default_rng(BOOTSTRAP_SEED + int(date.strftime("%Y%m%d")))
        draws = rng.integers(0, bin_count, size=(BOOTSTRAP_ITERATIONS, bin_count))
        boot_char = char[draws].sum(axis=1)
        boot_streamer = streamer[draws].sum(axis=1)
        boot_ibi = boot_streamer / (boot_char + boot_streamer)
        low, high = np.percentile(boot_ibi, [2.5, 97.5])
        observed = streamer.sum() / (char.sum() + streamer.sum())
        ci_rows.append({
            "stream_date": date,
            "detector_version": DETECTOR_VERSION,
            "observed_ibi": observed,
            "ci_low": low,
            "ci_high": high,
            "bootstrap_iterations": BOOTSTRAP_ITERATIONS,
            "block_minutes": BIN_MINUTES,
            "bins": bin_count,
            "valid_mentions": int(char.sum() + streamer.sum()),
        })
        print(f"{date.date()} IBI={observed:.3f} CI=[{low:.3f}, {high:.3f}] bins={bin_count}")

    pd.DataFrame(series_rows).to_csv(SERIES_PATH, index=False, encoding="utf-8-sig")
    pd.DataFrame(ci_rows).to_csv(CI_PATH, index=False, encoding="utf-8-sig")
    print(json.dumps({"series_rows": len(series_rows), "streams": len(ci_rows), "series": str(SERIES_PATH), "ci": str(CI_PATH)}, indent=2))


if __name__ == "__main__":
    main()

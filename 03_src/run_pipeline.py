from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

from fetch import load_chat_export
from metrics import extract_chat_df, summarize_gta6, summarize_window
from name_detector import DETECTOR_VERSION
from window_selector import select_representative_window


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "01_data" / "raw"
SAMPLE_DIR = ROOT / "01_data" / "sample"
FIGURE_DIR = ROOT / "05_figures"
SUMMARY_PATH = ROOT / "01_data" / "daily_ibi_summary.csv"
GTA6_SUMMARY_PATH = ROOT / "01_data" / "gta6_attention_summary.csv"
MIN_WINDOW_MENTIONS = 30


def date_from_path(path: Path) -> pd.Timestamp:
    match = re.search(r"(\d{4}-\d{2}-\d{2})", path.stem)
    if not match:
        raise ValueError(f"Cannot find a YYYY-MM-DD date in {path.name}")
    return pd.Timestamp(match.group(1))


def infer_content_type(title: str) -> str:
    normalized = title.lower()
    has_nopixel_context = bool(
        re.search(r"\b(?:nopixel|rp)\b", normalized)
        or re.search(r"\bgta\s*(?:5|v)\b", normalized)
        or re.search(r"\bgta\b(?!\s*(?:6|vi))", normalized)
    )
    has_gta6_context = bool(
        re.search(
        r"\b(?:gta\s*(?:6|vi)|grand\s+theft\s+auto\s*(?:6|vi))\b",
        normalized,
        )
    )
    if has_nopixel_context:
        return "nopixel"
    if has_gta6_context:
        return "gta6"
    return "other"


def process_stream(path: Path) -> tuple[dict, pd.DataFrame | None]:
    payload = load_chat_export(path)
    chat = extract_chat_df(payload)
    video = payload.get("video")
    video = video if isinstance(video, dict) else {}
    title = str(video.get("title", "") or "")
    content_type = infer_content_type(title)
    duration_hours = (chat.index.max() - chat.index.min()).total_seconds() / 3600
    common = {
        "stream_date": date_from_path(path),
        "content_type": content_type,
        "detector_version": DETECTOR_VERSION,
        "vod_id": video.get("id"),
        "title": title,
        "stream_start": chat.index.min(),
        "stream_end": chat.index.max(),
        "duration_hours": round(duration_hours, 2),
    }

    if content_type == "gta6":
        return {**common, **summarize_gta6(chat)}, None

    segment = summarize_window(chat, min_mentions=1)
    window_selection = select_representative_window(chat)
    window = summarize_window(
        window_selection["window_df"],
        min_mentions=MIN_WINDOW_MENTIONS,
    )

    row = {
        **common,
        **segment,
        "window_start": window_selection["window_start"],
        "window_end": window_selection["window_end"],
        "window_median_messages_per_minute": round(
            window_selection["median_messages_per_minute"], 2
        ),
        "window_message_count": window["message_count"],
        "window_character_mentions": window["character_mentions"],
        "window_streamer_mentions": window["streamer_mentions"],
        "window_both_mentions": window["both_mentions"],
        "window_valid_mentions": window["valid_mentions"],
        "window_ibi_score": window["ibi_score"],
    }
    return row, window_selection["window_df"]


def write_anonymized_sample(
    stream_date: str,
    window: pd.DataFrame,
) -> None:
    """Write a small, username-free sample for the public repository."""
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    output_path = SAMPLE_DIR / f"{stream_date}_window.json"

    examples = []
    for name_type in ("character", "streamer", "both", "neither"):
        subset = window.loc[
            (window["name_type"] == name_type) & ~window["is_automated"]
        ]
        for _, row in subset.head(3).iterrows():
            text = re.sub(r"https?://\S+", "[link]", row["text"])
            text = re.sub(r"@\w+", "@user", text)
            examples.append(
                {
                    "created_at": row.name.isoformat(),
                    "text": text,
                    "name_type": row["name_type"],
                }
            )

    payload = {
        "metadata": {
            "source": "TwitchDownloader chat export",
            "description": "Anonymized examples from a median-density window.",
            "usernames_included": False,
        },
        "messages": examples,
    }
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)


def write_figure(summary: pd.DataFrame) -> Path | None:
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("Skipping figure: install matplotlib to enable chart output.")
        return None

    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    figure, axis = plt.subplots(figsize=(11, 5))
    axis.plot(
        summary["stream_date"],
        summary["ibi_score"],
        marker="o",
        linewidth=2,
        color="#8b5cf6",
        label="Captured-segment IBI",
    )
    axis.set_ylim(0, 1)
    axis.set_title("Captured-segment Immersion Break Index")
    axis.set_xlabel("Observed stream date")
    axis.set_ylabel("IBI")
    axis.grid(alpha=0.25)
    axis.legend()
    figure.autofmt_xdate()
    figure.tight_layout()
    output_path = FIGURE_DIR / "daily_ibi.png"
    figure.savefig(output_path, dpi=220, bbox_inches="tight")
    plt.close(figure)
    return output_path


def write_svg_figure(summary: pd.DataFrame) -> Path:
    """Write a dependency-free chart that can be displayed on GitHub."""
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    output_path = FIGURE_DIR / "daily_ibi.svg"

    width, height = 1200, 580
    left, right, top, bottom = 90, 45, 70, 95
    plot_width = width - left - right
    plot_height = height - top - bottom
    dates = [value.date().isoformat() for value in summary["stream_date"]]
    values = [float(value) for value in summary["ibi_score"]]
    period = (
        f"{summary['stream_date'].min():%Y-%m-%d} to "
        f"{summary['stream_date'].max():%Y-%m-%d}"
    )

    def x_position(index: int) -> float:
        if len(values) == 1:
            return left + plot_width / 2
        return left + index * plot_width / (len(values) - 1)

    def y_position(value: float) -> float:
        return top + (1 - value) * plot_height

    points = " ".join(
        f"{x_position(index):.1f},{y_position(value):.1f}"
        for index, value in enumerate(values)
    )

    grid = []
    for tick in (0.0, 0.25, 0.5, 0.75, 1.0):
        y = y_position(tick)
        grid.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{width - right}" '
            f'y2="{y:.1f}" stroke="#303746" stroke-width="1" />'
        )
        grid.append(
            f'<text x="{left - 16}" y="{y + 5:.1f}" text-anchor="end" '
            f'fill="#aeb7c6" font-size="18">{tick:.2f}</text>'
        )

    markers = []
    for index, (date, value) in enumerate(zip(dates, values)):
        x = x_position(index)
        y = y_position(value)
        markers.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="#a78bfa" />'
        )
        markers.append(
            f'<text x="{x:.1f}" y="{y - 16:.1f}" text-anchor="middle" '
            f'fill="#f5f7fa" font-size="17">{value:.3f}</text>'
        )
        markers.append(
            f'<text x="{x:.1f}" y="{height - 42}" text-anchor="middle" '
            f'fill="#aeb7c6" font-size="13">{date[5:]}</text>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<rect width="100%" height="100%" fill="#0e1117" />
<text x="{left}" y="38" fill="#f5f7fa" font-size="26" font-weight="700">Captured-segment Immersion Break Index</text>
<text x="{left}" y="{height - 10}" fill="#7f8a9d" font-size="16">{period} · NoPixel only · IBI is a naming-behavior proxy</text>
{''.join(grid)}
<polyline points="{points}" fill="none" stroke="#8b5cf6" stroke-width="4" />
{''.join(markers)}
</svg>
"""
    output_path.write_text(svg, encoding="utf-8")
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the IBI chat analysis.")
    parser.add_argument(
        "--date",
        help="Process one date, for example 2026-09-08. Defaults to all files.",
    )
    args = parser.parse_args()

    if not RAW_DIR.exists():
        raise FileNotFoundError(f"Raw data directory not found: {RAW_DIR}")

    paths = sorted(RAW_DIR.glob("*.json"))
    if args.date:
        paths = [path for path in paths if args.date in path.stem]
    if not paths:
        raise FileNotFoundError("No matching raw JSON files were found.")

    nopixel_rows = []
    gta6_rows = []
    first_window = None
    seen_sources: dict[tuple[object, object, object], str] = {}
    for path in paths:
        print(f"Processing {path.name}...")
        row, window = process_stream(path)
        source_key = (
            row.get("vod_id"),
            row.get("stream_start"),
            row.get("stream_end"),
        )
        if source_key in seen_sources:
            print(
                f"  Skipping duplicate source of {seen_sources[source_key]}: "
                f"{source_key}"
            )
            continue
        seen_sources[source_key] = path.name

        if row["content_type"] == "nopixel":
            nopixel_rows.append(row)
            print(
                f"  type=NoPixel messages={row['message_count']:,} "
                f"IBI={row['ibi_score']:.3f} "
                f"valid_mentions={row['valid_mentions']:,}"
            )
        elif row["content_type"] == "gta6":
            gta6_rows.append(row)
            print(
                f"  type=GTA6 messages={row['message_count']:,} "
                f"streamer_mentions={row['streamer_mention_messages']:,} "
                f"protagonist_mentions={row['protagonist_mention_messages']:,}"
            )
        else:
            print(f"  Skipping unsupported content type: {row['title']}")
            continue

        if row["content_type"] == "nopixel" and first_window is None:
            first_window = window

    if not nopixel_rows:
        raise ValueError("No NoPixel streams were found.")

    summary = pd.DataFrame(nopixel_rows).sort_values("stream_date")
    summary.to_csv(SUMMARY_PATH, index=False, encoding="utf-8-sig")
    figure_path = write_figure(summary)
    svg_path = write_svg_figure(summary)

    if gta6_rows:
        gta6_summary = pd.DataFrame(gta6_rows).sort_values("stream_date")
        gta6_summary.to_csv(GTA6_SUMMARY_PATH, index=False, encoding="utf-8-sig")
        print(f"Saved {GTA6_SUMMARY_PATH}")

    if first_window is not None:
        first_date = summary.iloc[0]["stream_date"].date().isoformat()
        write_anonymized_sample(first_date, first_window)

    print(f"Saved {SUMMARY_PATH}")
    print(f"Saved {svg_path}")
    if figure_path is not None:
        print(f"Saved {figure_path}")


if __name__ == "__main__":
    main()

from __future__ import annotations

import csv
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "01_data" / "raw"
MANIFEST_PATH = ROOT / "01_data" / "raw_manifest.csv"


def parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def filename_date(path: Path) -> str | None:
    match = re.search(r"\d{4}-\d{2}-\d{2}", path.stem)
    return match.group(0) if match else None


def audit_file(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        payload = json.load(handle)

    comments = payload.get("comments", [])
    times = [
        parse_timestamp(comment["created_at"])
        for comment in comments
        if comment.get("created_at")
    ]
    comment_ids = [
        comment.get("_id")
        for comment in comments
        if comment.get("_id") is not None
    ]
    duplicate_ids = len(comment_ids) - len(set(comment_ids))

    first_time = min(times) if times else None
    last_time = max(times) if times else None
    duration_hours = (
        (last_time - first_time).total_seconds() / 3600
        if first_time and last_time
        else None
    )
    content_date = first_time.date().isoformat() if first_time else None
    name_date = filename_date(path)
    metadata_date = None
    title = None
    video = payload.get("video")
    vod_id = None
    if isinstance(video, dict):
        vod_id = video.get("id")
        title = video.get("title")
        if video.get("created_at"):
            metadata_date = str(video["created_at"])[:10]

    empty_bodies = sum(
        1
        for comment in comments
        if not str(
            (comment.get("message") or {}).get("body", "")
            if isinstance(comment.get("message"), dict)
            else comment.get("message", "")
        ).strip()
    )

    return {
        "file": path.name,
        "vod_id": vod_id,
        "twitch_url": (
            f"https://www.twitch.tv/videos/{vod_id}" if vod_id else None
        ),
        "size_mb": round(path.stat().st_size / 1024 / 1024, 1),
        "comments": len(comments),
        "duration_h": round(duration_hours, 2) if duration_hours else None,
        "first_utc": first_time.isoformat() if first_time else None,
        "last_utc": last_time.isoformat() if last_time else None,
        "name_date": name_date,
        "content_date": content_date,
        "metadata_date": metadata_date,
        "date_ok": bool(
            name_date
            and content_date
            and abs(
                (
                    date.fromisoformat(name_date)
                    - date.fromisoformat(content_date)
                ).days
            )
            <= 1
        ),
        "duplicate_ids": duplicate_ids,
        "empty_bodies": empty_bodies,
        "title": title,
    }


def print_table(rows: list[dict]) -> None:
    headers = (
        "file",
        "size_mb",
        "comments",
        "duration_h",
        "name_date",
        "content_date",
        "metadata_date",
        "date_ok",
        "duplicate_ids",
        "empty_bodies",
    )
    widths = {
        header: max(len(header), *(len(str(row[header])) for row in rows))
        for header in headers
    }
    print("  ".join(header.ljust(widths[header]) for header in headers))
    print("  ".join("-" * widths[header] for header in headers))
    for row in rows:
        print("  ".join(str(row[header]).ljust(widths[header]) for header in headers))


def write_manifest(rows: list[dict]) -> None:
    fields = (
        "file",
        "vod_id",
        "twitch_url",
        "title",
        "size_mb",
        "comments",
        "duration_h",
        "first_utc",
        "last_utc",
        "name_date",
        "content_date",
        "metadata_date",
        "date_ok",
        "duplicate_ids",
        "empty_bodies",
    )
    with MANIFEST_PATH.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    paths = sorted(RAW_DIR.glob("*.json"))
    if not paths:
        raise FileNotFoundError(f"No raw JSON files found in {RAW_DIR}")

    rows = []
    errors = []
    for path in paths:
        try:
            rows.append(audit_file(path))
        except Exception as exc:
            errors.append((path.name, str(exc)))

    print_table(rows)
    print()
    print("TOTAL_FILES", len(paths))
    print("TOTAL_COMMENTS", sum(row["comments"] for row in rows))
    print("TOTAL_HOURS", round(sum(row["duration_h"] or 0 for row in rows), 2))
    print("DATE_MISMATCHES", sum(not row["date_ok"] for row in rows))
    print("DUPLICATE_IDS", sum(row["duplicate_ids"] for row in rows))
    print("EMPTY_BODIES", sum(row["empty_bodies"] for row in rows))
    write_manifest(rows)
    print("MANIFEST", MANIFEST_PATH)

    if errors:
        print("\nERRORS")
        for name, message in errors:
            print(name, message)

    print("\nTIMES_AND_TITLES")
    for row in rows:
        print(
            row["file"],
            "|",
            row["first_utc"],
            "->",
            row["last_utc"],
            "|",
            row["title"],
        )

    print("\nSAME_TIME_RANGES")
    grouped: dict[tuple[str | None, str | None], list[dict]] = {}
    for row in rows:
        grouped.setdefault((row["first_utc"], row["last_utc"]), []).append(row)
    for group in grouped.values():
        if len(group) < 2:
            continue
        id_sets = []
        for row in group:
            with (RAW_DIR / row["file"]).open(encoding="utf-8") as handle:
                payload = json.load(handle)
            id_sets.append(
                {
                    comment["_id"]
                    for comment in payload.get("comments", [])
                    if comment.get("_id")
                }
            )
        shared = set.intersection(*id_sets)
        union = set.union(*id_sets)
        print(
            " | ".join(row["file"] for row in group),
            "shared_ids=",
            len(shared),
            "union_ids=",
            len(union),
            "overlap=",
            round(len(shared) / len(union), 4) if union else 0,
        )


if __name__ == "__main__":
    main()

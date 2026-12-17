from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from fetch import load_chat_export
from metrics import extract_chat_df
from run_pipeline import infer_content_type


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "01_data" / "raw"
WORK_DIR = ROOT / "work" / "validation"
SAMPLE_PATH = WORK_DIR / "annotation_sample.csv"
KEY_PATH = WORK_DIR / "annotation_key.csv"
SEED = 20261207

NAME_TOKEN_PATTERN = re.compile(
    r"\b(?:jean|paul|jp|pierre|felix|xqc)\b",
    re.IGNORECASE,
)
HANDLE_PATTERN = re.compile(r"@\w+")
URL_PATTERN = re.compile(r"https?://\S+")
SYSTEM_PREFIX_PATTERN = re.compile(
    r"^\S+\s+(?=(?:subscribed|is gifting|has been following|gifted))",
    re.IGNORECASE,
)


def sanitize_text(value: object) -> str:
    text = " ".join(str(value or "").split())
    text = URL_PATTERN.sub("[link]", text)
    text = HANDLE_PATTERN.sub("@user", text)
    text = SYSTEM_PREFIX_PATTERN.sub("user ", text)
    if text.startswith("="):
        text = "'" + text
    return text


def collect_no_pixel_messages() -> pd.DataFrame:
    frames = []
    for path in sorted(RAW_DIR.glob("*.json")):
        payload = load_chat_export(path)
        video = payload.get("video")
        video = video if isinstance(video, dict) else {}
        content_type = infer_content_type(str(video.get("title", "") or ""))
        if content_type != "nopixel":
            continue

        chat = extract_chat_df(payload)
        messages = pd.DataFrame(
            {
                "source_file": path.name,
                "source_vod_id": video.get("id"),
                "timestamp_utc": chat.index,
                "target_message": chat["text"].map(sanitize_text).to_numpy(),
                "context_before": chat["text"].shift(1).map(sanitize_text).to_numpy(),
                "context_after": chat["text"].shift(-1).map(sanitize_text).to_numpy(),
                "machine_label": chat["name_type"].to_numpy(),
                "is_automated": chat["is_automated"].to_numpy(),
            }
        )
        messages["has_name_token"] = messages["target_message"].str.contains(
            NAME_TOKEN_PATTERN,
            regex=True,
            na=False,
        )
        messages["record_id"] = (
            path.stem + "_" + pd.Series(range(len(messages))).astype(str)
        )
        messages["stream_date"] = pd.Timestamp(
            re.search(r"\d{4}-\d{2}-\d{2}", path.stem).group(0)
        )
        frames.append(messages)

    if not frames:
        raise ValueError("No NoPixel messages were found.")
    return pd.concat(frames, ignore_index=True)


def sample_pool(
    pool: pd.DataFrame,
    count: int,
    used_ids: set[str],
    rng: pd.Series,
) -> pd.DataFrame:
    candidates = pool.loc[~pool["record_id"].isin(used_ids)]
    if candidates.empty or count <= 0:
        return candidates.head(0)
    size = min(count, len(candidates))
    random_state = int(rng.iloc[0] % (2**32 - 1))
    sampled = candidates.sample(n=size, random_state=random_state)
    used_ids.update(sampled["record_id"])
    return sampled


def main() -> None:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    messages = collect_no_pixel_messages()

    rng = pd.Series(
        pd.util.hash_pandas_object(
            messages["record_id"].astype(str),
            index=False,
        )
    )
    pools = {
        "character": messages.loc[messages["machine_label"] == "character"],
        "streamer": messages.loc[messages["machine_label"] == "streamer"],
        "both": messages.loc[messages["machine_label"] == "both"],
        "hard_neither": messages.loc[
            (messages["machine_label"] == "neither")
            & messages["has_name_token"]
        ],
        "random": messages,
    }
    targets = {
        "character": 60,
        "streamer": 60,
        "both": 25,
        "hard_neither": 35,
        "random": 20,
    }

    used_ids: set[str] = set()
    sampled_frames = []
    for stratum, target in targets.items():
        sampled = sample_pool(pools[stratum], target, used_ids, rng)
        sampled = sampled.copy()
        sampled["sampling_stratum"] = stratum
        sampled_frames.append(sampled)

    sample = pd.concat(sampled_frames, ignore_index=True)
    if len(sample) < 200:
        remaining = messages.loc[~messages["record_id"].isin(used_ids)]
        fill = remaining.sample(
            n=min(200 - len(sample), len(remaining)),
            random_state=SEED,
        ).copy()
        fill["sampling_stratum"] = "random_fill"
        sample = pd.concat([sample, fill], ignore_index=True)

    sample = sample.sample(frac=1, random_state=SEED).head(200).reset_index(drop=True)
    sample.insert(0, "sample_id", [f"V{i:03d}" for i in range(1, len(sample) + 1)])

    export_columns = [
        "sample_id",
        "stream_date",
        "timestamp_utc",
        "context_before",
        "target_message",
        "context_after",
        "human_label",
        "confidence",
        "notes",
        "record_id",
        "source_file",
        "source_vod_id",
    ]
    sample["human_label"] = ""
    sample["confidence"] = ""
    sample["notes"] = ""
    sample["stream_date"] = sample["stream_date"].dt.strftime("%Y-%m-%d")
    sample["timestamp_utc"] = sample["timestamp_utc"].dt.strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    sample[export_columns].to_csv(SAMPLE_PATH, index=False, encoding="utf-8-sig")

    key_columns = [
        "sample_id",
        "record_id",
        "source_file",
        "source_vod_id",
        "timestamp_utc",
        "machine_label",
        "sampling_stratum",
        "is_automated",
        "target_message",
    ]
    sample[key_columns].to_csv(KEY_PATH, index=False, encoding="utf-8-sig")

    print("MESSAGES_IN_SCOPE", len(messages))
    print("SAMPLE_ROWS", len(sample))
    print("SAMPLE_PATH", SAMPLE_PATH)
    print("KEY_PATH", KEY_PATH)
    print(sample["sampling_stratum"].value_counts().to_string())


if __name__ == "__main__":
    main()

from __future__ import annotations

import pandas as pd

try:
    from .name_detector import (
        detect_names,
        is_automated_event,
        mentions_gta6_protagonist,
        mentions_gta6_title,
    )
except ImportError:
    from name_detector import (
        detect_names,
        is_automated_event,
        mentions_gta6_protagonist,
        mentions_gta6_title,
    )

def extract_chat_df(raw_json_data):
    """
    Takes the raw JSON dict from TwitchDownloader and returns a clean DataFrame.
    """
    comments = raw_json_data.get("comments", [])
    if not comments:
        raise ValueError("The JSON file does not contain any comments.")

    df = pd.DataFrame(comments)

    def get_text(msg):
        if isinstance(msg, dict):
            return str(msg.get("body", "") or "")
        return str(msg or "")

    if "message" not in df.columns:
        raise ValueError("The JSON comments do not contain a 'message' field.")
    if "created_at" not in df.columns:
        raise ValueError("The JSON comments do not contain a 'created_at' field.")

    df["text"] = df["message"].apply(get_text)
    df["time"] = pd.to_datetime(df["created_at"], format="mixed", utc=True)

    if "_id" in df.columns:
        df = df.drop_duplicates(subset="_id", keep="first")

    df = df.sort_values("time").set_index("time")
    df["is_automated"] = df["text"].apply(is_automated_event)
    df["name_type"] = df["text"].apply(detect_names)
    df["gta6_protagonist_mention"] = df["text"].apply(
        mentions_gta6_protagonist
    )
    df["gta6_title_mention"] = df["text"].apply(mentions_gta6_title)
    return df


def calculate_ibi(
    character_mentions: int,
    streamer_mentions: int,
    min_mentions: int = 1,
) -> float | None:
    """Return streamer-name share, or None when the denominator is too small."""
    valid_mentions = int(character_mentions) + int(streamer_mentions)
    if valid_mentions < min_mentions:
        return None
    return int(streamer_mentions) / valid_mentions


def summarize_window(df: pd.DataFrame, min_mentions: int = 1) -> dict:
    """Summarize identity mentions in any slice of chat."""
    counts = df["name_type"].value_counts()
    character = int(counts.get("character", 0))
    streamer = int(counts.get("streamer", 0))
    both = int(counts.get("both", 0))
    valid_mentions = character + streamer

    return {
        "message_count": int(len(df)),
        "character_mentions": character,
        "streamer_mentions": streamer,
        "both_mentions": both,
        "valid_mentions": valid_mentions,
        "ibi_score": calculate_ibi(character, streamer, min_mentions),
        "has_enough_mentions": valid_mentions >= min_mentions,
    }


def summarize_gta6(df: pd.DataFrame) -> dict:
    """Summarize secondary attention-shift signals for a GTA6 segment."""
    streamer_messages = int(
        df["name_type"].isin(["streamer", "both"]).sum()
    )
    protagonist_messages = int(df["gta6_protagonist_mention"].sum())
    title_messages = int(df["gta6_title_mention"].sum())
    attention_messages = int(
        (
            df["name_type"].isin(["streamer", "both"])
            | df["gta6_protagonist_mention"]
            | df["gta6_title_mention"]
        ).sum()
    )
    rate_base = len(df) / 1000 if len(df) else 0

    def per_1000(count: int) -> float | None:
        return round(count / rate_base, 3) if rate_base else None

    return {
        "message_count": int(len(df)),
        "streamer_mention_messages": streamer_messages,
        "protagonist_mention_messages": protagonist_messages,
        "gta6_title_mention_messages": title_messages,
        "attention_mention_messages": attention_messages,
        "streamer_per_1000": per_1000(streamer_messages),
        "protagonist_per_1000": per_1000(protagonist_messages),
        "gta6_title_per_1000": per_1000(title_messages),
    }


def get_mention_counts(df: pd.DataFrame, freq: str = "5min") -> pd.DataFrame:
    """Return message and identity-mention counts for each time bucket."""
    counts_df = pd.DataFrame(
        {
            "message_count": df.resample(freq).size(),
            "character_mentions": df["name_type"]
            .eq("character")
            .resample(freq)
            .sum(),
            "streamer_mentions": df["name_type"]
            .eq("streamer")
            .resample(freq)
            .sum(),
            "both_mentions": df["name_type"].eq("both").resample(freq).sum(),
        }
    ).fillna(0)

    return counts_df.astype(int)

from __future__ import annotations

import pandas as pd


def select_representative_window(
    df: pd.DataFrame,
    window_minutes: int = 30,
) -> dict:
    """
    Select the window whose average chat density is closest to the stream median.

    This window is for qualitative inspection only. Daily IBI should be computed
    over the full stream.
    """
    if df.empty:
        raise ValueError("Cannot select a window from an empty DataFrame.")

    messages_per_minute = df.resample("1min").size()
    if len(messages_per_minute) < window_minutes:
        raise ValueError("The stream is shorter than the requested window.")

    median_density = float(messages_per_minute.median())
    rolling_density = messages_per_minute.rolling(
        f"{window_minutes}min"
    ).mean()
    window_end = (rolling_density - median_density).abs().idxmin()
    window_start = window_end - pd.Timedelta(minutes=window_minutes)
    window = df.loc[window_start:window_end].copy()

    return {
        "window_start": window_start,
        "window_end": window_end,
        "median_messages_per_minute": median_density,
        "window_df": window,
    }

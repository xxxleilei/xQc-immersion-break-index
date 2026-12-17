import re

DETECTOR_VERSION = "regex-v2-2026-12-14"

# Character names used by the streamer in NoPixel.
CHARACTER_PATTERN = re.compile(
    r"\b(?:jean(?:\s+fucking)?\s+paul|pierre(?:\s+paul)?|jp)\b",
    re.IGNORECASE,
)

# Exclude @mentions and common emotes such as xqcL, xqcW and xqc7.
STREAMER_PATTERN = re.compile(
    r"(?<!\@)\b(?:xqc|felix)(?!L|W|7|\w)\b",
    re.IGNORECASE,
)

# Twitch user notices are not ordinary chat messages. Keep these patterns
# narrower than words such as "subs", because real viewers also use that word.
AUTOMATED_EVENT_PATTERN = re.compile(
    r"(?:"
    r"has been following"
    r"|subscribed\s+(?:at|with)\s+(?:tier|prime)"
    r"|is\s+gifting\b.*\bsubs?\b"
    r"|gifted\s+(?:a\s+)?tier"
    r"|gifted\s+a\s+total"
    r"|cheer\d+"
    r"|raided\s+the\s+channel"
    r"|subtember\s+is\s+here"
    r"|currently\s+has\s+\d+\s+subscribers"
    r"|generated\s+by\s+ai\.?\s+may\s+make\s+mistakes"
    r")",
    re.IGNORECASE,
)

URL_PATTERN = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)

GTA6_PROTAGONIST_PATTERN = re.compile(
    r"\b(?:jason|lucia)\b",
    re.IGNORECASE,
)

GTA6_TITLE_PATTERN = re.compile(
    r"\b(?:gta\s*(?:6|vi)|grand\s+theft\s+auto\s*(?:6|vi))\b",
    re.IGNORECASE,
)

# Backwards-compatible name for older notebooks.
SPAM_PATTERN = AUTOMATED_EVENT_PATTERN


def is_automated_event(text: str) -> bool:
    """Return True for known Twitch event messages that are not audience chat."""
    if not isinstance(text, str):
        return False
    return bool(AUTOMATED_EVENT_PATTERN.search(URL_PATTERN.sub(" ", text)))


def mentions_gta6_protagonist(text: str) -> bool:
    """Return True when a message mentions Jason or Lucia."""
    return isinstance(text, str) and bool(GTA6_PROTAGONIST_PATTERN.search(text))


def mentions_gta6_title(text: str) -> bool:
    """Return True when a message explicitly mentions GTA 6 or GTA VI."""
    return isinstance(text, str) and bool(GTA6_TITLE_PATTERN.search(text))


def detect_names(text: str) -> str:
    """Classify a message as character, streamer, both, or neither."""
    if not isinstance(text, str) or not text.strip():
        return "neither"

    text_without_urls = URL_PATTERN.sub(" ", text)
    if is_automated_event(text_without_urls):
        return "neither"

    has_character = bool(CHARACTER_PATTERN.search(text_without_urls))
    has_streamer = bool(STREAMER_PATTERN.search(text_without_urls))

    if has_character and has_streamer:
        return "both"
    if has_character:
        return "character"
    if has_streamer:
        return "streamer"
    return "neither"

# Methodology

## Scope

The current V1 analysis observes explicit audience references to the roleplay
character and to the real streamer. It does not measure immersion directly and
does not make causal claims from event comparisons.

## Processing pipeline

1. Load a TwitchDownloader JSON export.
2. Remove duplicate comment IDs and parse timestamps as UTC.
3. Remove known automated Twitch event messages.
4. Classify each message as `character`, `streamer`, `both` or `neither`.
5. Compute the headline IBI from the complete captured NoPixel segment.
6. Select one 30-minute median-density window only for qualitative inspection.
7. Report counts and an insufficient-data marker when a denominator is too
   small.

## IBI

```text
IBI = streamer_mentions / (character_mentions + streamer_mentions)
```

Messages containing both identity groups are reported separately and are not
included in the denominator.

## Known limitations

- Regex matching cannot infer intent and can produce false positives.
- The character names can have unrelated meanings in chat.
- Automated-event filtering is template-based.
- A single median-density window does not represent the identity-mention ratio.
- Most captures are two-hour segments rather than complete broadcasts.
- The data covers selected dates, not complete calendar months.
- GTA6 is a single-player game rather than a roleplay server and is analyzed as
  a separate attention-shift block.

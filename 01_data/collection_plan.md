# October 2026 collection plan

Scope: nine NoPixel streams from October 7 onward, with two hours of chat
captured per stream.

## Date and window plan

| Date | Stratum | Capture window |
|---|---|---|
| 2026-10-07 | Routine high-stakes RP | 10–130 minutes after entering NoPixel |
| 2026-10-08 | Routine conflict | 10–130 minutes after entering NoPixel |
| 2026-10-09 | Real-life / OOC interruption | Capture the full approximately 2-hour stream |
| 2026-10-12 | NoPixel news / meta discussion | 30 minutes before the meta segment through 90 minutes after |
| 2026-10-14 | Routine story | 10–130 minutes after entering NoPixel |
| 2026-10-15 | Routine high-stakes RP | 10–130 minutes after entering NoPixel |
| 2026-10-19 | Server mechanics controversy | 30 minutes before the arrest/carry dispute through 90 minutes after |
| 2026-10-28 | Routine story | 10–130 minutes after entering NoPixel |
| 2026-10-31 | Server-wide special event | 30 minutes before the Halloween event through 90 minutes after |

Five streams are routine-story samples and four are event samples. This is a
purposeful stratified sample, not a random sample of every October stream.

## File naming

Save one TwitchDownloader chat JSON per date in `01_data/raw/`:

```text
2026-10-07.json
2026-10-08.json
2026-10-09.json
2026-10-12.json
2026-10-14.json
2026-10-15.json
2026-10-19.json
2026-10-28.json
2026-10-31.json
```

Do not place raw exports in `01_data/sample/`.

## Notes

- Use each event's exact VOD timestamp rather than guessing from the recap date.
- If a proposed window runs outside the VOD, shift the full two-hour window
  earlier and record the adjustment.
- The headline metric is `captured-segment IBI`; for a two-hour export this
  means the complete captured segment, not the entire original broadcast.

## November 2026 migration block

November is a separate secondary analysis, not a continuation of the NoPixel
IBI series. GTA VI single-player is not a roleplay server, so Jason/Lucia
mentions must not be treated as the same construct as Jean Paul mentions.

Capture four two-hour streams when the VODs are available:

| Date | Context | Capture window |
|---|---|---|
| 2026-11-03 | NoPixel before GTA VI launch | 10–130 minutes after entering NoPixel |
| 2026-11-05 | NoPixel before GTA VI launch | 10–130 minutes after entering NoPixel |
| 2026-11-19 | GTA VI launch | First two hours after menus/tutorial, once actual gameplay begins |
| 2026-11-20 | GTA VI follow-up | First two hours after loading into gameplay |

Optional additions:

- One later NoPixel stream if xQc actually returns during November.
- One more documentary NoPixel event if the character-arc records make the
  event window unambiguous.

Report November as an attention-shift panel:

- NoPixel presence versus GTA VI presence;
- references to xQc/Felix;
- references to Jean Paul/Pierre;
- references to GTA VI protagonists or the title, kept in a separate category.

Do not add GTA VI rows directly to `daily_ibi_summary.csv`. The pipeline writes
their streamer, protagonist and title-mention signals to
`gta6_attention_summary.csv`.

# When Chat Remembers xQc.

### xQc Immersion Break Index · NoPixel audience study

[![Open the Live Dashboard](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://remember-xqc.streamlit.app/)

> A serious study of a very unserious identity problem.
> Made by a fan, for the people who type **JP IS BACK** before the stream has even finished settling. **xqcLLLLL**

![Captured-segment IBI across captured NoPixel streams](05_figures/daily_ibi.svg)

## Why a fan would build this

There is a strange little moment in xQc's NoPixel streams when two worlds share one screen.

Jean Paul is arguing about casino money, chasing a bad idea, or somehow talking his way out of trouble. Everyone can see the character. Everyone also knows exactly who is behind him. Chat moves between those worlds in real time — sometimes by typing `JP`, sometimes by typing `xQc`, and sometimes by saying both in the same breath.

I wanted to know whether that boundary could be measured without flattening all the chaos into a boring sentiment score.

So this began as a fan project: one person, a lot of captured chat, and a question that would not leave me alone. Then it grew into something more careful — an end-to-end data pipeline, a manually validated measurement, a frozen holdout, an interactive product, and a long list of honest limitations.

It is still a love letter to the xQc community. It just happens to be written in Python.

## What the project does

- Analyzes **754,367 NoPixel chat messages** across **18 captured segments**.
- Keeps **2 GTA6 captures** separate as an attention-shift comparison.
- Separates explicit references to **Jean Paul / Pierre / JP** from references to **xQc**.
- Validates the Regex detector with **200 development messages** and a disjoint **100-message holdout**.
- Ships a dark, interactive dashboard with event highlights, a single-stream explorer, anonymized chat evidence, GTA6 signals, and validation results.

## One chart, one question

Across the 18 NoPixel captures, captured-segment IBI ranges from **0.319** on 2026-10-19 to **0.860** on 2026-11-03. The mean is **0.596**.

The corrected Regex achieves on the frozen 100-message holdout:

- Unweighted precision: **98.2%**
- Unweighted recall: **96.4%**
- Unweighted F1: **97.3%**
- Reweighted precision: **99.97%**
- Reweighted recall: **74.9%**

The reweighted recall stays visible because the hard cases are real: playful variants such as `PAPERLESS PAUL` and `Jean da Paul` are still missed. IBI is a useful behavioral proxy, not a truth machine.

## How it works

```text
TwitchDownloader chat JSON
→ duplicate removal and UTC timestamps
→ URL and automated-event filtering
→ character / streamer name classification
→ captured-segment IBI
→ manual validation and revision
→ interactive dashboard
```

```text
IBI = streamer mentions / (character mentions + streamer mentions)
```

The headline score uses the complete captured NoPixel segment. Uncertainty is estimated by bootstrapping five-minute chat blocks, preserving some of the temporal clustering that an independent-message interval would ignore. One 30-minute median-density window is kept only for qualitative inspection. Messages containing both identity groups are reported separately and excluded from the denominator.

GTA6 is kept out of the IBI series because single-player protagonist mentions are not equivalent to roleplay identity mentions.
Sensitivity checks show that the ordering is essentially unchanged when `both`-name messages are assigned to the character or streamer side (Spearman rank correlation 0.998; maximum IBI shift below 0.02). Dropping common aliases such as `JP`, `Pierre`, and `Felix` changes the level and ordering much more (rank correlation 0.736), making the naming lexicon an explicit interpretive boundary.

## The dashboard

The Streamlit product has four views:

1. **Overview** — the observed spectrum with 95% block-bootstrap intervals, event highlights, highest/lowest captures, and the metric definition.
2. **Stream Explorer** — compare captured and window IBI, inspect the five-minute JP/xQc pulse inside one stream, then read anonymized messages behind the score.
3. **GTA6 Attention** — compare xQc, protagonist, and GTA6-title references per 1,000 messages.
4. **Validation & Method** — development-set revision, frozen holdout results, limitations, and downloadable tables.

## Run locally

```powershell
python -m pip install -r requirements.txt
python 03_src/run_pipeline.py
python 03_src/build_chat_gallery.py
python 03_src/build_timeline_analysis.py
python 03_src/build_sensitivity_analysis.py
streamlit run 04_app/streamlit_app.py
```

Run tests:

```powershell
python -m unittest discover -s tests
```

## Evidence and reproducibility

- `01_data/daily_ibi_summary.csv`: current NoPixel results from Regex v2.
- `01_data/results/baseline/`: frozen pre-revision results.
- `01_data/gta6_attention_summary.csv`: separate GTA6 attention signals.
- `01_data/ibi_5min_series.csv`: five-minute character and streamer mention counts for all NoPixel captures.
- `01_data/ibi_confidence_intervals.csv`: block-bootstrap uncertainty intervals for captured-segment IBI.
- `01_data/ibi_sensitivity.csv`: main IBI plus three definition-sensitivity variants.
- `06_docs/sensitivity_report.md`: interpretation and limits of the sensitivity checks.
- `01_data/raw_manifest.csv`: source VOD inventory and completeness audit.
- `06_docs/validation_report.md`: development-set and holdout validation.
- `06_docs/rule_revision_report.md`: before/after corpus impact of detector revision.
- `01_data/sample/`: anonymized chat examples used by the dashboard.

## Data, privacy, and limitations

Raw Twitch exports are excluded from Git. Public samples are anonymized and filtered. Full annotation workbooks and contexts that may contain third-party usernames remain local rather than being redistributed.

The 18 captured NoPixel segments are selected observations, not a probability sample. Event comparisons are descriptive and do not establish causality. Regex remains imperfect; the 100-message holdout is frozen and is not reused for tuning.

This is an unofficial fan project and is not affiliated with xQc, NoPixel, Twitch, or Rockstar Games.

---

谢谢大家 OVO 我是 retard T_T

This is a sophomore student project. It is honestly pretty rough, and I am still learning. Thank you for reading.

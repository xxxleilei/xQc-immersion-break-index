# Rule revision: regex v1 to v2

Detector version: `regex-v2-2026-12-14`

## Changes

The 200-row manual development sample identified systematic name-detection
errors. The revised rule now:

- removes URLs before identity matching;
- filters automated subscriber-count messages;
- filters AI-generated stream summaries;
- recognizes the explicit variant `Jean Fucking Paul`.

## Corpus impact

Across 18 NoPixel captured segments:

| Measure | Baseline | Revised | Change |
|---|---:|---:|---:|
| Character mentions | 4,057 | 4,059 | +2 |
| Streamer mentions | 5,825 | 4,775 | -1,050 |
| Valid mentions | 9,882 | 8,834 | -1,048 |
| Mean captured-segment IBI | 0.655 | 0.596 | -0.058 |

The largest absolute IBI revisions were:

| Stream date | Baseline IBI | Revised IBI | Change |
|---|---:|---:|---:|
| 2026-10-08 | 0.680 | 0.579 | -0.101 |
| 2026-10-31 | 0.645 | 0.552 | -0.092 |
| 2026-09-30 | 0.586 | 0.502 | -0.085 |
| 2026-09-26 | 0.494 | 0.419 | -0.075 |

The consistent reduction in streamer mentions matches the development-set
error analysis: URL and automated notices were contaminating the IBI numerator.

## Evidence retention

The pre-revision results are preserved in `01_data/results/baseline/`.
The current result files contain the revised detector output.

## Validation boundary

The original 200 messages were used to discover and define these rule changes.
They are a development set, not an unbiased final test set.

The revised detector was evaluated on a disjoint 100-row holdout. Results are reported in `06_docs/validation_report.md`; the holdout must not be used for further rule tuning.

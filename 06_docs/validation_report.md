# Manual validation report

Status: development-set review, 2026-12-14

## Scope

- 18 NoPixel streams
- 754,367 chat messages
- 26,574 messages containing a name-related token
- 200 manually labeled messages

The sample is stratified rather than a simple random sample:

| Sampling stratum | Messages |
|---|---:|
| Regex character prediction | 60 |
| Regex streamer prediction | 60 |
| Regex both prediction | 25 |
| Name token but Regex `neither` | 35 |
| Random chat | 20 |

All 200 rows were labeled. The human label distribution was:

| Human label | Messages |
|---|---:|
| character | 58 |
| streamer | 40 |
| both | 26 |
| ambiguous | 29 |
| unrelated | 37 |
| system | 10 |

## Binary identity-detection results

This table collapses human labels into identity mentions (`character`,
`streamer`, `both`) and non-identity messages (`unrelated`, `system`).
`ambiguous` rows are excluded.

Sample-size results:

| Outcome | Messages |
|---|---:|
| True positive | 123 |
| False positive | 19 |
| False negative | 1 |
| True negative | 28 |

- Precision: 86.6%
- Recall: 99.2%
- F1: 92.5%

Because the sample intentionally oversamples rare and hard cases, these
unweighted figures are not estimates for all chat messages. Reweighting by each
stratum's population gives:

- Precision: 81.4%
- Recall: 81.4%
- F1: 81.4%

The weighted recall is provisional because only 9 non-ambiguous samples came
from the 16,638-message hard-negative stratum.

## Class-level findings

| Regex class | Sampled | Exact human match | Ambiguous | Main issue |
|---|---:|---:|---:|---|
| character | 60 | 57 | 3 | Some malformed Jean Paul variants were missed |
| streamer | 60 | 40 | 0 | URL and system-message contamination |
| both | 25 | 25 | 0 | No errors in this sample |

The streamer class is the main concern. Only 40 of 60 sampled Regex-positive
messages were confirmed as streamer mentions. Repeated false positives came
from:

- xQc inside URLs;
- self-promotional link messages;
- automated subscriber notices;
- AI-generated stream summaries.

This matters because streamer mentions are the numerator of IBI. The baseline
IBI values are therefore likely upward-biased before rule revision.

## Resolved human-label review

Two initial labeling errors were identified and corrected by the annotator:

- V039, `pierre drip god omega`: changed from `unrelated` to `character`.
- V087, `@user more time to watch jp Pog`: changed from `system` to
  `character`.

Most remaining ambiguous rows are malformed names or puns such as `jean pole`,
`Jean Polio`, and `POWERFUL PAUL`. Treating these as ambiguous is defensible
unless the rule definition is expanded.

## Decision

The 200-row sample is a development set. Rule changes based on these errors must
be tested on a fresh held-out sample before claiming improved accuracy.

Required next steps:

1. Freeze the baseline validation metrics above.
2. Strip URLs before Regex matching.
3. Expand automated-event filtering for subscriber counts and AI summaries.
4. Re-run the NoPixel IBI analysis.
5. Label 75–100 fresh stratified holdout messages to evaluate the revised rule.

## Independent holdout result

The revised rule was evaluated on 100 new messages with no overlap with the development set.

| Human label | Messages |
|---|---:|
| character | 22 |
| streamer | 25 |
| both | 9 |
| ambiguous | 28 |
| unrelated | 5 |
| system | 11 |

Among non-ambiguous messages: 54 true positives, 1 false positive, 2 false negatives, and 15 true negatives.

- Unweighted precision: 98.2%
- Unweighted recall: 96.4%
- Unweighted F1: 97.3%
- Reweighted precision: 99.97%
- Reweighted recall: 74.9%
- Reweighted F1: 85.6%

The reweighted recall is imprecise because only 12 non-ambiguous messages came from the hard-negative stratum. It indicates residual risk from name variants rather than a precise population estimate.

Residual disagreements:

- H020, `PAPERLESS PAUL LOL`: Regex misses a playful character-name variant.
- H070, `Jean da Paul`: Regex misses another character-name variant.
- H053: a Fossabot title message contains `xQc` and `JP`, but the human label correctly treats it as `system`.

The holdout is now frozen and must not be used for further rule tuning. This closes the independent validation stage for V1.

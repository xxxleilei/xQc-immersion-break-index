# Sensitivity analysis

This analysis tests whether the observed stream ordering depends on a small number of definition choices. It does not retrain or revise the frozen Regex v2 detector.

## Variants

1. **Main IBI**: messages naming `Jean Paul`, `Pierre`, `Pierre Paul`, or `JP` are character mentions; `xQc` and `Felix` are streamer mentions. `both` messages are excluded from the denominator.
2. **Both toward character**: add `both` to the character count.
3. **Both toward streamer**: add `both` to the streamer count.
4. **Core names only**: keep `Jean Paul`, `Pierre Paul`, and `xQc`; remove common aliases such as `JP`, `Pierre`, and `Felix`.

## Results

| Variant | Spearman rank correlation with main | Maximum rank shift | Maximum absolute IBI change |
|---|---:|---:|---:|
| Both toward character | 0.9979 | 1 | 0.0189 |
| Both toward streamer | 0.9979 | 1 | 0.0185 |
| Core names only | 0.7358 | 6 | 0.5437 |

Treating dual-name messages as character- or streamer-leaning has almost no effect on the 18-stream ordering. This is the expected result because `both` messages are rare.

Alias scope matters much more. `JP` is a common explicit reference to Jean Paul, so removing it increases the streamer share sharply. The main index therefore describes audience naming under a defined lexicon; it should not be interpreted as a universal, lexicon-free immersion score.

Full stream-level values are in `01_data/ibi_sensitivity.csv`.

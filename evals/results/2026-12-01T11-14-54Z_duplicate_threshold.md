# Near-duplicate threshold calibration (2026-12-01)

Embedding model `voyage-4-lite`. Copies are synthetic string edits of 40 items per dataset (seed 20261201).

## Closest neighbour of items that are not copies

The hardest honest test: each item's most similar item with different text.

- **clinic_tickets_v1** (200 items, compared with any other item): median 0.907, p90 0.991, p99 0.997, max 0.997
- **clinic_tickets_v2** (200 items, compared with any other item): median 0.811, p90 0.991, p99 0.997, max 0.997
- **clinic_mixed_v1.1** (245 items, compared with items in other files): median 0.734, p90 0.826, p99 0.957, max 0.967
- **clinic_tickets_v1 against clinic_tickets_v2** (two exports, 31 items): median 0.866, p90 0.908, p99 0.973, max 0.997

Pairs with word-for-word identical text are left out of those numbers. They score 1.0 at any threshold, so they would be flagged whatever we pick:

- **clinic_tickets_v1**: 133 of 200 items have an identical-text twin in the same dataset
- **clinic_tickets_v2**: 63 of 200 items have an identical-text twin in the same dataset
- **clinic_mixed_v1.1**: 0 of 245 items have an identical-text twin in the same dataset

## Similarity of edited copies to their original

- **re-export (new ID)** (n=120): median 1.000, p90 1.000, p99 1.000, max 1.000
- **lowercase, no punctuation** (n=120): median 0.986, p90 0.992, p99 0.995, max 1.000
- **forwarded (FWD: and signature)** (n=120): median 0.964, p90 0.981, p99 0.988, max 0.990
- **trimmed (last quarter cut)** (n=120): median 0.950, p90 0.979, p99 0.993, max 0.994
- **reworded (up to 3 synonyms)** (n=120): median 0.989, p90 0.999, p99 1.000, max 1.000

## What each threshold does

Left: how many non-copies get flagged (lower is better). Right: how many copies get caught (higher is better).

| Threshold | Mixed non-copies flagged (of 245) | Ticket non-copies flagged (of 431) | re-export (new ID) | lowercase, no punctuation | forwarded (FWD: and signature) | trimmed (last quarter cut) | reworded (up to 3 synonyms) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0.80 | 47 | 267 | 100% | 100% | 100% | 98% | 100% |
| 0.81 | 40 | 259 | 100% | 100% | 100% | 98% | 100% |
| 0.82 | 31 | 243 | 100% | 100% | 100% | 98% | 100% |
| 0.83 | 20 | 238 | 100% | 100% | 100% | 98% | 100% |
| 0.84 | 17 | 234 | 100% | 100% | 100% | 98% | 100% |
| 0.85 | 15 | 233 | 100% | 100% | 100% | 98% | 100% |
| 0.86 | 10 | 225 | 100% | 100% | 100% | 97% | 100% |
| 0.87 | 8 | 214 | 100% | 100% | 100% | 93% | 100% |
| 0.88 | 6 | 199 | 100% | 100% | 100% | 91% | 100% |
| 0.89 | 6 | 196 | 100% | 100% | 97% | 87% | 100% |
| 0.90 | 6 | 195 | 100% | 99% | 95% | 83% | 98% |
| 0.91 | 4 | 182 | 100% | 98% | 91% | 82% | 98% |
| 0.92 | 4 | 173 | 100% | 97% | 90% | 73% | 98% |
| 0.93 | 4 | 167 | 100% | 94% | 88% | 60% | 97% |
| 0.94 | 4 | 160 | 100% | 93% | 86% | 57% | 96% |
| 0.95 | 4 | 141 | 100% | 90% | 79% | 52% | 95% |
| 0.96 | 2 | 123 | 100% | 88% | 58% | 32% | 91% |
| 0.97 | 0 | 89 | 100% | 82% | 33% | 18% | 80% |
| 0.98 | 0 | 69 | 100% | 65% | 15% | 7% | 63% |
| 0.99 | 0 | 43 | 100% | 26% | 0% | 2% | 48% |

Five highest scores among the mixed non-copies: 0.967, 0.967, 0.957, 0.957, 0.910.

Current setting: `duplicate_threshold = 0.93`.

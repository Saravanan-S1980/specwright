# Classify eval: doc_types_hard_v1

- Model: claude-haiku-5-5
- Run at: 2026-12-06T18-06-51Z
- **Accuracy: 14 of 15 (93.3%)**, target 95%
- Cost: $0.0033, 25.1s

## Confusion table

| true \ said | ticket | interview | sop | idea | transcript | requirement |
| --- | --- | --- | --- | --- | --- | --- |
| ticket | 3 | 0 | 0 | 0 | 0 | 0 |
| interview | 0 | 2 | 0 | 0 | 0 | 0 |
| sop | 0 | 0 | 2 | 0 | 0 | 0 |
| idea | 1 | 0 | 0 | 2 | 0 | 0 |
| transcript | 0 | 0 | 0 | 0 | 3 | 0 |
| requirement | 0 | 0 | 0 | 0 | 0 | 2 |

## Mistakes

- `request_tracker.xlsx`: expected idea, got ticket. Model said: It is a table of short customer and staff requests, each with an ID, requester, status and vote count, which matches a help-desk style request log rather than a spec or meeting notes.

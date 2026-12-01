# 0021: The near-duplicate threshold

Date: 2026-12-01

## Context

The exact-file check in the upload route hashes the bytes, so it catches the same file twice and nothing else. A second export of the same help desk, a ticket pasted with a new ID, or an email forwarded with "FWD:" on top all get through. A copy counted twice raises that problem's frequency, and frequency is how Specwright ranks problems.

Session 16 asks for a flag, not a rejection, when a new item's embedding is close to an existing item's. The open question is how close: a threshold too low flags every pair of tickets about the same problem, and one too high misses real copies.

## Decision

**Threshold: cosine similarity of 0.93 or higher** between the new item and its best match among items already in the project. It's a setting (`SPECWRIGHT_DUPLICATE_THRESHOLD`). The upload response reports `near_duplicate_threshold` so a caller can see which one was used.

**What we compare.** The `qa` chunk text of each searchable item (a transcript answer comes with its question), embedded with the same model and cache as search. Not the bare text: "Yes, every time." would match every other "Yes, every time." Not the contextualized text: it costs a model call and describes the document, not the item. Interviewer turns and turns under four words have no chunk, so they are never flagged.

**What we don't compare.** Items inside the same upload. A ticket export that holds the same complaint forty times is telling us something true. Only items already stored in earlier uploads count.

**Flag, don't reject.** The response lists `{id, duplicate_of, similarity}` for up to 50 items and always gives the full `near_duplicate_count`. The evidence is stored either way. Two people can report one problem in nearly the same words, and that is evidence. If the check can't run (Voyage is down), the upload still succeeds and `near_duplicate_error` says why.

## How 0.93 was chosen

`evals/calibrate_duplicates.py` measures both mistakes on the clinic datasets (`voyage-4-lite`, results in `evals/results/*_duplicate_threshold.md`).

**Items that aren't copies.** For each item, the most similar item with different text:

| Set | Result |
| --- | --- |
| `clinic_mixed_v1.1`, items in other files (245) | median 0.734, p90 0.826, p99 0.957 |
| Five highest | 0.967, 0.967, 0.957, 0.957, 0.910 |
| Tickets (v1, v2 and v1 against v2) | p90 0.991 |

The five highest in the mixed set are two pairs, counted from both sides, and then one outlier at 0.910. The two pairs are remarks that both meetings make: "How many other clinics asked?" against "How many clinics have asked?", and two versions of the closing "Anything else? Thanks all." Flagging those is defensible. After them, the highest non-copy is 0.910 (two interviewees describing a late SMS reminder in different words). That is a gap, and 0.93 sits in it: 0.02 above the highest real non-copy.

**Copies.** 40 items per dataset (120 in all), each copied five ways, similarity to the original:

| Edit | Caught at 0.93 | Caught at 0.95 | Caught at 0.90 |
| --- | --- | --- | --- |
| Re-export, new ID (same text) | 100% | 100% | 100% |
| Lowercase, no punctuation | 94% | 90% | 99% |
| Reworded (up to 3 synonyms) | 97% | 95% | 98% |
| Forwarded ("FWD:" and a signature) | 88% | 79% | 95% |
| Trimmed (last quarter cut) | 60% | 52% | 83% |

0.90 catches more copies but sits 0.01 under the highest real non-copy, and any new pair of interviews could cross it. 0.95 gives margin but misses a fifth of forwarded copies. I'm choosing 0.93 and accepting the trimmed copies: a pasted fragment is a weaker claim to be the same item.

## What the calibration can't tell us

- **The ticket datasets can't set the threshold.** They are templated: 133 of the 200 tickets in v1 and 63 of 200 in v2 have a word-for-word twin, and the top tenth of their different-text neighbours score 0.99 or more. Any threshold flags them. In a real help desk "Cannot log in" from fifty customers is fifty tickets, so a second export would show many flags that aren't copies. That is the reason the response flags instead of rejecting. The honest cure is a signal other than text (same ticket ID, same timestamp), and ingest doesn't keep the timestamp yet.
- **The copies are synthetic string edits** with a fixed seed. Real duplicates are messier: a different person summarizing the same call, a changed sentence order. I haven't measured those.
- **The non-copy evidence is 245 items in 6 files.** The gap between 0.910 and 0.957 is two pairs wide. One more pair of interviews could land inside it. Re-run the script when the datasets grow, and when the embedding model changes (similarity values aren't comparable across models).

## Alternatives considered

- **Reject above the threshold.** Cheaper to explain, wrong for templated or high-volume sources, and a false reject loses evidence silently.
- **Compare within the same upload too.** Flags the forty-identical-complaints case. That is signal, not a mistake.
- **Compare the contextualized chunks.** Free similarity from text we already have, but the context line describes the document, so every SOP step would look alike.
- **Use text hashes after normalising case and punctuation.** Catches two of the five edits at zero cost, and none of the reworded or trimmed ones. Worth adding as a cheaper first pass if the embedding call at upload becomes a cost.
- **A per-source threshold** (tickets higher than interviews). Probably right eventually. One number is enough to start.

## Consequences

- Each upload embeds its new items and re-reads the existing items' embeddings from the disk cache. That is a few Voyage calls per upload at most (batched), and N small file reads. With a few thousand items it is fast. It should move to stored vectors when evidence moves to a database.
- Retrieval and duplicate checks share the embedding cache, so a flagged upload costs nothing extra to index.

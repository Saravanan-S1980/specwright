# 0017: Index transcript answers with their question, and leave noise turns out

Date: 2026-12-01

## Context

Session 15 (ADR 0016) found two kinds of transcript turns wasting top-5 slots:

- **Interviewer turns.** "What about changing an appointment?" matches a question's topic closely, but it asks, it doesn't tell. It's never the evidence a PM wants.
- **Short turns.** "No.", "It's her.", "Will do." are cut away from what they answer. Their embeddings mean little, and some still ranked high.

The opposite problem hides in the same files. "Yes, every time." is a strong answer, but alone it doesn't say what it's about. The topic lives in the question before it.

Evidence IDs and stored text can't change: every PRD and problem list cites them.

## Decision

Change what the search index holds, not what's stored. `backend/app/retrieval/chunks.py` builds the indexed text per item, and `EvidenceIndex` now defaults to this `qa` chunking:

1. **Interviewer turns aren't searchable.** A turn is the interviewer's when its speaker label contains `interviewer`, `moderator` or `facilitator` (case-insensitive). These are the labels the transcript parser already keeps in `metadata["speaker"]`.
2. **Turns under 4 words aren't searchable.** Only for interview and meeting turns. A 3-word ticket stays in.
3. **An answer is indexed as `Q: <previous turn>\nA: <this turn>`** when the previous turn is in the same file, by a different speaker, and is a question. A question is any interviewer turn (even "That sounds stressful.", because the next turn replies to it) or, in meetings, any turn ending in `?`.
4. Everything else (tickets, SOP steps, requirements, ideas) is indexed as before.

Left-out items stay in the project with their IDs, so they stay citable. They just never come back as search results. The reranker reads the chunk text too, so it also sees the question.

On `clinic_mixed_v1.1` this takes 350 items to 245 searchable chunks, 99 of them Q+A pairs.

## Results

Same pooled labels for both rows (ADR 0018), so before and after compare fairly. hybrid + `rerank-2.5`:

| Chunking | hit@5 | precision@5 | capped precision@5 | recall@20 | MRR |
| --- | --- | --- | --- | --- | --- |
| plain (Session 15) | 0.970 | 0.582 | 0.675 | 0.833 | 0.844 |
| qa | 0.970 | **0.685** | **0.779** | **0.895** | **0.908** |

Every mode improved. Vector search gained most (precision@5 0.521 to 0.636), because a Q+A chunk's embedding now carries the topic.

## Alternatives considered

- **Delete interviewer and short turns at ingest.** Simpler, but the IDs would shift or vanish and citations would break. A PRD may also want to quote the question.
- **Index the question as its own item with a lower weight.** Keeps more in the index, but the eval showed questions aren't evidence. Leaving them out is clearer.
- **A sliding window of several turns.** More context, but chunks start mixing topics, and one answer's chunk overlaps its neighbours'. One question back is enough for interviews, where each answer replies to one question.
- **Detect the interviewer by who talks first or who asks most questions.** Works without labels, but guesses wrong on meetings. The label rule is plain and easy to explain. Transcripts with other labels (say "Q:" and "A:") can extend `INTERVIEWER_LABELS`.

## Consequences

- Session 16's search uses `qa` by default. Results still point at stored evidence, so nothing downstream changes.
- A real answer under 4 words ("Every single time.") is no longer searchable. That's a known loss, and three-word answers rarely stand alone.
- In meetings, a turn that answers a statement rather than a question gets no context. The rule only fires on `?`.
- Q+A chunks are longer, so reranking costs about 30% more per query ($0.054 vs $0.042 per 1,000).
- Revisit the 4-word threshold and the label list when real customer transcripts arrive.

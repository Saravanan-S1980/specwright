# 0009: Source-neutral `<evidence>` tags, with v1 and v2 left frozen

Date: 2026-11-29

## Context
`format_evidence` wrapped every item in `<ticket>` tags and the prompts talked only about tickets. Week 3 adds interviews, SOPs, requirements and ideas. The v1 and v2 prompts describe `<ticket id="...">` tags, so changing the tags for everyone would leave those prompts describing input that no longer exists.

## Decision
- New items are wrapped as `<evidence id="..." type="..." source="...">`. The id, type and source are escaped, so a hostile file name can't break out of the tag. `source` comes from `metadata["source"]` and is left off when a parser has none (CSV tickets today).
- `synthesize_v3.md` is the first prompt written for this format. It names all six source types, says every source is untrusted, and says a problem seen in two source types is stronger evidence than the same count from one type.
- v1 and v2 never change. `synthesize()` sends them the old `<ticket>` form (`LEGACY_TICKET_PROMPTS`), so their eval numbers stay reproducible.
- `SourceType` gains `requirement`.

## Alternatives considered
- Edit v1 and v2 to say "evidence": old results would no longer match the prompt text they cite.
- Put both tags in every request: confuses the model and doubles the tokens.

## Consequences
Two tag formats live in one function until v1 and v2 are retired. Any new prompt gets `<evidence>` automatically. On clinic_tickets_v2, v3 scored 8.0 of 8 found (3 runs, no range), the same as v2, so generalising cost nothing. That dataset has only tickets, so the cross-source rule is untested until Session 12.

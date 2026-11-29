# 0010: Parsers are plain code, one module per input shape

Date: 2026-11-29

## Context
Week 3 adds meeting notes, interviews, SOPs, requirements and ideas. A PRD needs to cite "turn 14 of the first meeting", not "the meeting", so every input must be split into small pieces with stable IDs before any model sees it.

## Decision
- Parsers are deterministic Python, no AI: `transcript.py` (IDs `M01-T014`), `document.py` (`D02-P007`), `idea.py` (`I01`).
- The number is the file's position among the project's files, passed in by the caller, so IDs don't collide across files.
- `router.py` picks a parser from the extension plus an explicit `source_type`, and rejects combinations that make no sense (an interview as a .pdf). Guessing the type is Session 11.
- Interviews and meeting notes share the `M` prefix and the transcript parser. The `source_type` still differs, so synthesis can count source types.
- IDs are numbered after empty items are dropped, so there are no gaps.
- `.txt` and `.pdf` headings are guessed with a rule (short line, no end punctuation, where a paragraph just ended). PDFs lose blank lines in text extraction, so we can't rely on them. `.md` and `.docx` use real heading markup.

## Alternatives considered
- Let Claude split files: costs money, changes between runs, and IDs wouldn't be stable.
- Split every PDF line into its own Evidence: simpler, but cuts sentences in half.

## Consequences
The heading guess can be wrong on odd layouts. Scanned PDFs raise a clear error until OCR exists. Deleting a file and re-uploading the rest shifts the file numbers, so IDs are stable per upload order, not forever.

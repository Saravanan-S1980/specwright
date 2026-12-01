# 0013: Excel and Word inputs reuse the existing parsers

Date: 2026-11-29

## Context
Teams keep ticket exports and idea backlogs in Excel, and meeting minutes in Word or PDF. Session 13 adds those formats. The risk is copying: a second ticket parser for Excel would drift from the CSV one, and a second transcript parser for Word would split turns differently.

## Decision
- **One table core.** `ingest/spreadsheet.py` reads an `.xlsx` into rows of text and finds columns by alias. `tickets.py` has one function, `tickets_from_rows`, that both the CSV and Excel parsers call, so the ID, body and title aliases live in one place.
- **Everything becomes text at the edge.** Excel stores `1001` as a float and a date as a datetime. `cell_text` turns them into `"1001"` and `"2026-03-04"` before any parser sees them. A ticket ID of `1001.0` would break citations.
- **Excel tickets use the first sheet with an ID column and a body column**, and record the sheet name. A cover sheet or a pivot tab in front doesn't matter. If no sheet qualifies, the error lists the sheets it checked.
- **Idea backlogs are one Evidence per row**, IDs `I03-R012`. The row number counts non-blank rows, like turn numbers in transcripts, so IDs have no gaps. The text comes from the first non-empty of `idea`, `description`, `summary`, `title`; a row with both a title and a description keeps both. A sheet with a single filled cell and no header is one idea (`I03-R001`). A real backlog on a later sheet beats a stray cell on an earlier one.
- **Word and PDF meetings go through the transcript parser.** `document.extract_text` pulls the text out (Word paragraphs separated by blank lines, PDF pages joined by a newline so a turn can span a page) and `parse_transcript` does the splitting. Word headings are dropped: they label a meeting, nobody said them.
- **Old `.xls` is rejected** with a message asking for `.xlsx`. Supporting it needs another library (xlrd) for a format Excel replaced in 2007.
- **Header matching ignores case, spaces and underscores**, so "Submitted by" and `submitted_by` match.
- **The classifier sees an `.xlsx` as CSV text**, the same shape as a CSV upload, so it needs no new prompt.

## Alternatives considered
- Convert every spreadsheet to CSV text first and reuse the CSV parsers: loses the sheet name and the real cell types.
- Let Claude read the spreadsheet: costs money, and IDs wouldn't be stable.
- Number idea rows by the sheet's own row number: matches what a person sees in Excel, but blank rows would leave gaps, and a CSV has no such numbering.

## Consequences
Formulas are read as their last saved value, so a file never opened in Excel after a formula was added may show blanks. A Word table wasn't read at first (only paragraphs); Session 17 reads tables as rows, see ADR 0022. Hidden sheets are ignored. Scanned PDFs still need OCR.

## What the classifier scored on the new files
`doc_types_v1` (33 files): 100% on all 3 runs. `doc_types_hard_v1` (15 files): 14 of 15 on all 3 runs. The miss is `request_tracker.xlsx`, an idea backlog I gave a ref column, a status and a "requested by", so Haiku called it a ticket log. That is a fair mistake on a file built to be confusable, and I'm leaving it as a known miss and not tuning the prompt to it.

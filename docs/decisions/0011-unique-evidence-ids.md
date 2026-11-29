# 0011: Evidence IDs are unique per project, file numbers are never reused

Date: 2026-11-29

## Context
A PRD line cites evidence by ID, such as `M01-T014`. If two items share an ID, a citation can point at the wrong one and nobody notices. Three things could cause that: two ticket CSVs that both contain `T-0001`, a file number reused after a delete, and the same ID twice inside one file. Parsers get their number from the caller (ADR 0010), so the project has to hand out numbers safely.

## Decision
- `store.py` holds a per-project counter of the highest file number ever issued. It only goes up, so a deleted file's number stays retired.
- The route peeks at the next number, parses, and commits only on success. A file that fails to parse doesn't burn a number.
- `EvidenceStore.add_file` raises `DuplicateEvidenceError` (HTTP 409, naming the ID) if an ID is already in the project or repeats inside the file, and stores nothing.
- Tickets keep their own IDs, since users know them. If any ticket ID in a new file collides, the whole file is prefixed with its number: `F03:T-0001`. We prefix the whole file so one file never mixes two ID styles.
- File type comes from the caller or from Haiku (`stages/classify.py`). The route reports `classified_by` and the model's reason, so a wrong guess is visible and the caller can re-upload with `source_type`.
- Uploaded text reaches the classifier inside an escaped `<file>` tag, and its answer is limited to the six labels. A hostile file can at worst pick its own label.

## Alternatives considered
- Number files by counting how many exist: simplest, but a delete would hand out a used number again.
- Random IDs (UUIDs): never collide, but unreadable in a citation and unstable between runs.
- Always prefix ticket IDs: no collision logic, but it makes every ticket ID uglier and breaks the eval datasets' answer keys.
- Silently skip duplicates: hides a real data problem.

## Consequences
IDs are stable for the life of a project. The cost is that the counter and the evidence live in memory, so a restart resets both until Postgres arrives. `/tickets` now goes through the same path, so uploading the identical CSV twice adds a second copy under `F02:` IDs and doesn't error. Dedupe by content is a separate problem we haven't solved. Deleting a file is a new route (`DELETE /projects/{id}/files/{n}`) added so the "never reused" promise can be tested end to end.

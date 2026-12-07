# expense_mixed_v1.1

Same 298 evidence items as `expense_mixed_v1` (files and manifest are copies). The answer key adds 11 items to six problems, after the owner reviewed the evidence the model cited that the first key left untagged. Two other flagged items were reviewed and not added (`reviewed_not_added` in the key). See `docs/decisions/0036-add-reviewed-items-to-the-ledgerly-key.md`.

There is no `generate.py` here on purpose: running the v1 generator would rebuild the v1 key. `expense_mixed_v1` stays as it was, so old scores stay reproducible.

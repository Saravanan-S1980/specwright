# clinic_mixed_v1.1

Same 350 evidence items as `clinic_mixed_v1` (files and manifest are copies). The answer key adds one problem, P11, written by hand after a person read the evidence. See `docs/decisions/0015-add-p11-to-the-mixed-answer-key.md`.

There is no `generate.py` here on purpose: running the v1 generator would rebuild the v1 key. `clinic_mixed_v1` stays as it was, so old scores stay reproducible.

# 0015: Add P11 to the mixed answer key, by human judgment

Date: 2026-11-29

## Context
In Session 14, `synthesize_v4` raised a problem on `clinic_mixed_v1` that the answer key didn't list: staff print the day sheet because the admin tool has no live view. It showed up in all 3 runs (ADR 0014).

## Decision
I read the evidence the model cited and decided it is a real problem, so I added it to the key. The model surfaced it. A person judged it. The key doesn't follow whatever the model returns.

- **P11**: "Front desk works from a printed day sheet because the admin tool has no live view". Severity low, kind latent.
- **Evidence: `D10-P003` and `D10-P015` only.** P003 says the tool has no live view, so staff work from paper. P015 is the step where staff reconcile the sheet by hand. I left out `D10-P002` ("open today's schedule"). The model cited it in 1 of 3 runs, but it describes a login step, not the problem.
- Only one source type (the front-desk SOP) supports it. No ticket or interview mentions paper schedules.
- The new key lives in **`clinic_mixed_v1.1`**. The files and manifest are copies of v1. **`clinic_mixed_v1` is unchanged**, so every earlier row in the README still means what it said.
- **`clinic_mixed_v1.1` is now the eval default.** The default prompt is still `synthesize_v1`, so pass `--prompt`.
- Nothing in the files was edited to fit the key: P11 was already in the SOP.

## Alternatives considered
- Edit v1 in place: old scores would silently change meaning.
- Leave the key alone and keep counting P11 as noise: understates v4, and hides a real finding.
- Generate v1.1 from the v1 generator: it would rebuild the v1 key. v1.1 has no generator on purpose.

## Consequences
- This is a known bias: I added the answer after seeing what v4 said. v4's 11 of 11 on v1.1 is partly circular for P11, so don't read it as v4 finding a hidden answer. v4 and v3 should be compared on the 10 original problems.
- The key and the model now agree on P11 in 3 of 3 runs. v3 never raised it (it raised nothing latent in 2 of 3 runs).
- The one extra v4 still raises is the insurance half of P7, split into its own problem. I'm not adding it, because P7 already covers it (`D10-P009`).
- The eval's result filenames broke with a dot in the dataset name (`Path.with_suffix` cut them short and the summary overwrote run 1). Fixed with `with_ext`, with a test.

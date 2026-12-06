# Week 8 sessions

Start each in a **new** session on the `specwright` cloud environment, Sonnet 5.5 on High. End every session with: "Ask before adding anything beyond the brief. Open a pull request and explain each file in plain words." Use the next free ADR number. For human review, show me only flagged items with the reason.

## Session 25: prove Specwright is domain-neutral

Specwright is a general tool. CareSlot is only the fictional demo project used in tests, evals and screenshots. But every eval so far uses clinic data, and several product prompts use clinic examples ("patient", "appointment", "doctor's name"). Examples in a prompt pull the model toward that domain, and a reader of the repo can't tell the product from the demo.

> **1. Neutral product prompts.** In every prompt under `backend/app/prompts/` that the product uses (writers, critics, classifier, contextualizer, fixers), replace single-domain examples with neutral ones, or rotate examples across at least three unrelated domains (for example a clinic, a B2B expense-approval tool and an online store). Make new prompt versions; keep old ones frozen. Do the same for field descriptions in `schemas.py` and `stages/design.py` and docstrings in `app/`.
>
> **2. Judges take the domain as input.** Eval judge prompts that say "a health clinic's booking app" should instead receive a one-line dataset description from the dataset's README or manifest.
>
> **3. A guard test.** Add a test that fails if any product prompt (not eval judges, not tests, not datasets) contains words from a small denylist: careslot, clinic, patient, appointment, doctor. Comments that cite where a threshold was calibrated may name the dataset.
>
> **4. A second domain.** Build `evals/datasets/expense_mixed_v1/`: a fictional B2B expense-approval app ("Ledgerly"), synthetic only, with the same shape as clinic_mixed_v1.1: tickets, interviews (employees, approvers, a finance admin), meeting notes, an SOP, a requirements doc and ideas, with 10 planted problems (voiced and latent, single-source and cross-source) and 2 red herrings. Write it in a part of the session that hasn't read the new prompts. Run synthesize v4 (or the new version) with `--runs 3` on both datasets and report found, red herrings and cost per dataset. The goal is no meaningful drop on the new domain. Add README rows and an ADR. Thresholds calibrated on clinic data (near-duplicate 0.93) get re-checked on the new data and the result recorded.
>
> **5. README wording.** Make the README say clearly that Specwright is domain-neutral and that CareSlot and Ledgerly are fictional demo datasets.

## Session 26 onwards: the prototype generator

To be written after Session 25 lands.

"""The calibration script's pure helpers: the edits that make copies, and the neighbour scores."""

import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "evals"))

from calibrate_duplicates import (  # noqa: E402
    EDITS, edit_case_punct, edit_forwarded, edit_reworded, edit_trimmed, neighbour_scores,
)

TEXT = "The reminder arrived late, after my appointment was over!"


def test_every_edit_changes_the_text_except_a_reexport():
    rng = random.Random(1)
    for name, fn in EDITS.items():
        out = fn(TEXT, rng)
        assert (out == TEXT) == name.startswith("re-export"), name


def test_edits_do_what_their_names_say():
    rng = random.Random(1)
    assert edit_case_punct(TEXT, rng) == "the reminder arrived late after my appointment was over"
    assert edit_forwarded(TEXT, rng).startswith("FWD: ") and "Sent from my phone" in edit_forwarded(TEXT, rng)
    assert len(edit_trimmed(TEXT, rng).split()) < len(TEXT.split())
    reworded = edit_reworded(TEXT, rng)
    assert "notification" in reworded or "visit" in reworded or "delayed" in reworded


def test_edits_are_repeatable_with_the_same_seed():
    assert edit_reworded(TEXT, random.Random(7)) == edit_reworded(TEXT, random.Random(7))


def test_neighbour_scores_skip_self_identical_text_and_same_file():
    vectors = np.array([[1.0, 0.0], [1.0, 0.0], [0.6, 0.8], [0.0, 1.0]])
    texts = ["a", "a", "b", "c"]  # items 0 and 1 are word-for-word twins
    # Without a file rule: item 0's best match skips itself and its twin, so it is item 2 (0.6).
    assert np.allclose(neighbour_scores(vectors, texts, None)[0], 0.6)
    # With files: items 0 and 2 share a file, so item 0 can only match 1 (a twin, skipped) or 3 (0.0).
    files = ["x", "y", "x", "y"]
    assert np.allclose(neighbour_scores(vectors, texts, files)[0], 0.0)

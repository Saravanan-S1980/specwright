"""Session 23, ADR 0032: every acceptance criterion says where its Then happens: screen, message or system.

No model calls: this is the schema, the prompt and the old-feature path.
"""

import pytest
from pydantic import ValidationError

from app.config import settings
from app.llm import tool_schema
from app.schemas import AcceptanceCriterion, FeatureDraft
from app.stages import define


def test_a_criterion_takes_one_of_three_surfaces_or_none():
    for surface in ("screen", "message", "system"):
        assert AcceptanceCriterion(given="g", when="w", then="t", surface=surface).surface == surface
    assert AcceptanceCriterion(given="g", when="w", then="t").surface is None  # a feature saved before Session 23
    with pytest.raises(ValidationError):
        AcceptanceCriterion(given="g", when="w", then="t", surface="banner")


def test_a_feature_saved_without_surfaces_still_loads_from_json():
    old = {"given": "a booking", "when": "it is 08:00", "then": "an SMS arrives"}
    assert AcceptanceCriterion.model_validate(old).surface is None


def test_the_writer_is_shown_the_surface_as_a_closed_list():
    schema = tool_schema(FeatureDraft)
    criterion = schema["$defs"]["AcceptanceCriterion"]["properties"]["surface"]
    values = {v for branch in criterion["anyOf"] for v in branch.get("enum", [])}
    assert values == {"screen", "message", "system"}


def test_define_v5_is_the_default_and_v4_still_tells_the_writer_how_to_choose():
    assert settings.define_prompt == "define_v5"
    for name in ("define_v4", "define_v5"):  # v5 is v4 with neutral examples (Session 25); v4 stays frozen
        prompt = define.load_prompt(name)
        assert "Surface" in prompt and "message" in prompt and "system" in prompt
    prompt = define.load_prompt("define_v5")
    assert "Surface" in prompt and "message" in prompt and "system" in prompt
    assert "Surface" not in define.load_prompt("define_v3")  # v3 is frozen: the eval results that used it stay reproducible


def test_define_v6_is_v5_plus_one_system_rule_and_is_not_the_default():
    """Session 29, ADR 0043: a candidate fix for the testable-criteria drop. The owner decides after two runs of each; until then v5 is the default."""
    v5, v6 = define.load_prompt("define_v5"), define.load_prompt("define_v6")
    assert settings.define_prompt == "define_v5" and "define_v6" in define.available_prompts()
    added = [line for line in v6.splitlines() if line not in v5.splitlines()]
    assert len(added) == 1 and "must name what a tester reads" in added[0] and "sets up every value the Then compares" in added[0]
    assert [line for line in v5.splitlines() if line not in v6.splitlines()] == []  # nothing else changed

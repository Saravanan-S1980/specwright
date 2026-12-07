"""Session 25, ADR 0037: a design whose first write is too thin is thrown away and written again, once.

Thin means: under half of the screen and message criteria covered, or fewer screens than accepted features.
The model is scripted (no key, no network). Helpers come from test_design.py.
"""

import pytest

from app.llm import StructuredOutputError
from app.stages import design as design_stage
from app.stages.design import DesignSpec, FlowSet, ScreenInventory, render_markdown, weak_write_reason, write_design
from tests.test_design import good_inventory, make_spec, prd_with, reminders_feature, scripted, screen_draft


def inventories(monkeypatch, *answers, flows=None):
    """Script the writer, but give the screens call a different answer each time it is made (an exception is raised)."""
    seen = scripted(monkeypatch, flows=flows)
    inner = design_stage.call_structured
    seen["screen_calls"] = 0

    def writer(model, system, user, output_model):
        if output_model is not ScreenInventory:
            return inner(model, system, user, output_model)
        seen["screen_calls"] += 1
        answer = answers[min(seen["screen_calls"], len(answers)) - 1]
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(design_stage, "call_structured", writer)
    return seen


def thin_inventory() -> ScreenInventory:
    """One screen, no messages: the shape of a writer that gave up halfway."""
    return ScreenInventory(screens=[screen_draft("Home", ["FT-1.S1", "FT-1.S2"])], messages=[])


NO_FLOWS = {"FT-1": FlowSet(flows=[])}  # nothing names a criterion, so nothing is covered


# ---- the rule, on its own -------------------------------------------------------------------------

def test_a_complete_design_is_not_weak():
    assert weak_write_reason(make_spec(), accepted_features=1) == ""


def test_under_half_of_the_screen_and_message_criteria_is_weak_and_the_reason_says_how_many():
    no_messages = make_spec().model_copy(update={"messages": []})  # AC3 is lost, AC1 (a flow step) and AC2 (a state) remain
    assert weak_write_reason(no_messages, 1) == ""  # 2 of 3 is fine
    no_flows_either = no_messages.model_copy(update={"flows": []})  # now only AC2, on the error state, is left
    assert "it covers 1 of 3 screen and message criteria, under half" in weak_write_reason(no_flows_either, 1)
    no_states_either = no_flows_either.model_copy(update={"screens": [
        s.model_copy(update={"states": [st.model_copy(update={"criteria": []}) for st in s.states]}) for s in no_flows_either.screens]})
    assert "covers 0 of 3" in weak_write_reason(no_states_either, 1)


def test_a_system_criterion_does_not_count_toward_the_half():
    """AC4 is a behind-the-scenes note. A design with that and nothing else is still thin."""
    spec = make_spec().model_copy(update={"messages": [], "flows": [], "screens": [
        s.model_copy(update={"states": [st.model_copy(update={"criteria": []}) for st in s.states]}) for s in make_spec().screens]})
    assert spec.behind_the_scenes  # the system note is there
    assert "covers 0 of 3" in weak_write_reason(spec, 1)


def test_fewer_screens_than_accepted_features_is_weak():
    spec = make_spec().model_copy(update={"screens": make_spec().screens[:1]})
    reason = weak_write_reason(spec, accepted_features=3)
    assert "it has 1 screen for 3 accepted features" in reason
    assert weak_write_reason(make_spec(), accepted_features=3) == ""  # 3 screens for 3 features is the least that passes


def test_both_signs_are_named_when_both_are_true():
    spec = make_spec().model_copy(update={"screens": make_spec().screens[:1], "messages": [], "flows": []})
    reason = weak_write_reason(spec, accepted_features=3)
    assert "under half" in reason and "1 screen for 3" in reason and ";" in reason


# ---- the retry ------------------------------------------------------------------------------------

def test_a_good_first_write_is_kept_with_no_retry(monkeypatch):
    seen = inventories(monkeypatch, good_inventory())
    spec = write_design(prd_with(reminders_feature()))
    assert seen["screen_calls"] == 1 and spec.write_retry is None
    assert "written again" not in render_markdown(spec)


def test_a_first_write_that_covers_under_half_is_discarded_and_written_again(monkeypatch):
    seen = inventories(monkeypatch, thin_inventory(), good_inventory(), flows=NO_FLOWS)
    # NO_FLOWS applies to both writes: no flow step names a criterion, so only states and messages can cover anything.
    spec = write_design(prd_with(reminders_feature()))
    assert seen["screen_calls"] == 2
    retry = spec.write_retry
    assert retry and retry.outcome == "rewritten" and "covers 0 of 3" in retry.reason
    assert (retry.first_screens, retry.first_messages, retry.first_covered, retry.first_total) == (1, 0, 0, 3)
    assert (retry.second_screens, retry.second_covered) == (3, 2)  # AC2 on a state and AC3 in a message; no flow names AC1
    assert len(spec.screens) == 3 and len(spec.messages) == 1  # the second write is the one kept


def test_fewer_screens_than_accepted_features_triggers_the_retry(monkeypatch):
    two_features = prd_with(reminders_feature("FT-1"), reminders_feature("FT-2"))
    first = ScreenInventory(screens=[screen_draft("Home", ["FT-1.S1", "FT-1.S2", "FT-2.S1", "FT-2.S2"])],
                            messages=good_inventory().messages)  # one screen for two features
    seen = inventories(monkeypatch, first, good_inventory("FT-1"))
    spec = write_design(two_features)
    assert seen["screen_calls"] == 2
    assert spec.write_retry and "1 screen for 2 accepted features" in spec.write_retry.reason
    assert spec.write_retry.first_screens == 1 and len(spec.screens) == 3


def test_it_retries_at_most_once_and_keeps_the_second_write_even_if_it_is_thin(monkeypatch):
    seen = inventories(monkeypatch, thin_inventory(), thin_inventory(), good_inventory(), flows=NO_FLOWS)
    spec = write_design(prd_with(reminders_feature()))
    assert seen["screen_calls"] == 2  # not three: the third (good) answer is never asked for
    assert spec.write_retry.outcome == "rewritten" and len(spec.screens) == 1  # the loop and the checks take it from here


def test_if_the_second_write_fails_the_first_stands_and_the_error_is_recorded(monkeypatch):
    seen = inventories(monkeypatch, thin_inventory(), StructuredOutputError("no valid ScreenInventory after 2 attempts"), flows=NO_FLOWS)
    spec = write_design(prd_with(reminders_feature()))
    assert seen["screen_calls"] == 2
    assert spec.write_retry.outcome == "kept_first" and "ScreenInventory" in spec.write_retry.error
    assert len(spec.screens) == 1  # a thin design beats none


def test_a_first_write_that_fails_outright_is_not_retried(monkeypatch):
    seen = inventories(monkeypatch, StructuredOutputError("no valid ScreenInventory"))
    with pytest.raises(StructuredOutputError):
        write_design(prd_with(reminders_feature()))
    assert seen["screen_calls"] == 1  # the writer already tried twice inside call_structured; this rule is about thin, not broken


# ---- what the retry leaves behind -----------------------------------------------------------------

def test_the_retry_is_written_in_the_markdown_and_survives_saving(monkeypatch):
    inventories(monkeypatch, thin_inventory(), good_inventory(), flows=NO_FLOWS)
    spec = write_design(prd_with(reminders_feature()))
    assert "written again" in render_markdown(spec)
    assert DesignSpec.model_validate(spec.model_dump(mode="json")).write_retry == spec.write_retry


def test_a_design_saved_before_this_field_still_loads():
    old = make_spec().model_dump(mode="json")
    old.pop("write_retry", None)
    assert DesignSpec.model_validate(old).write_retry is None

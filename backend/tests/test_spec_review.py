"""Session 38: reviewing a spec from chat. Line numbers, "via chat", one section of defaults at a time, and an accept that names what is open.

No model and no network: the spec is saved straight into the store. tests/test_specify.py's draft has 16 proposals:
lines 1 to 14 are defaults (problem_statement 1, scope 2, solution_overview 2, solution_details 9), 15 is a decision (evals) and 16 is a question (open_items).
"""

import pytest

from app import spec_review
from app.decisions import DecisionLog
from app.spec_review import CHAT, accept_named, accept_section, line_at, open_lines_message, review_by_number, review_items
from app.specs import SpecNotAcceptableError, SpecReviewError, SpecStore
from app.stages.prd import CheckResult
from tests.spec_helpers import save_spec

P = "demo"
FT = "FT-1"


@pytest.fixture
def specs() -> SpecStore:
    store = SpecStore()
    save_spec(store, P)
    return store


def pending_by_section(store: SpecStore, kind: str | None = None) -> dict[str, int]:
    out: dict[str, int] = {}
    for item in review_items(store.latest(P, FT)):
        if kind is None or item.kind == kind:
            out[item.section] = out.get(item.section, 0) + 1
    return out


# ---- numbers -------------------------------------------------------------------------------

def test_a_line_number_counts_the_proposals_in_document_order_from_one(specs):
    items = review_items(specs.latest(P, FT))
    assert [i.number for i in items] == list(range(1, 17))
    assert [i.kind for i in items] == ["default"] * 14 + ["decision", "question"]
    assert items[0].section == "problem_statement" and items[-1].section == "open_items"
    assert items[-1].text == "Who pays for SMS?" and items[-1].reason  # the writer's reason travels with the line


def test_a_number_that_does_not_exist_names_the_numbers_that_do(specs):
    record = specs.latest(P, FT)
    for bad in (0, 17, -1, True):
        with pytest.raises(SpecReviewError, match="no line.*between 1 and 16.*get_spec_review"):
            line_at(record, bad)


def test_the_numbers_stay_put_while_lines_are_reviewed(specs):
    review_by_number(specs, P, FT, 3, "confirm")
    items = review_items(specs.latest(P, FT), only_open=False)
    assert [i.number for i in items] == list(range(1, 17))  # all 16 are still numbered
    assert [i.number for i in review_items(specs.latest(P, FT))] == [n for n in range(1, 17) if n != 3]  # and only 15 are open
    assert next(i for i in items if i.number == 3).status == "confirmed"


# ---- one line ------------------------------------------------------------------------------

def test_a_review_is_saved_as_via_chat_and_the_decisions_log_shows_it(specs):
    record, done = review_by_number(specs, P, FT, 15, "confirm")
    assert done.status == "confirmed" and done.kind == "decision"
    review = next(iter(record.reviews.values()))
    assert review.reviewed_by == CHAT == "via chat"
    decision = DecisionLog().events(P)[-1]
    assert (decision.kind, decision.by, decision.feature_id) == ("spec_line_decided", "via chat", FT)
    assert "95% arrive before the visit" in decision.text


def test_an_edit_keeps_the_users_words_and_a_question_edit_is_an_answer(specs):
    record, done = review_by_number(specs, P, FT, 16, "edit", "The clinic pays for SMS, 4 cents each.")
    assert done.status == "edited"
    assert spec_review.proposals(record)[15].final_text == "The clinic pays for SMS, 4 cents each."  # line 16: the user's words, not the writer's
    assert "The clinic pays for SMS" in DecisionLog().events(P)[-1].text


def test_a_reject_takes_the_text_as_its_reason(specs):
    review_by_number(specs, P, FT, 2, "reject", "We send nothing by SMS in phase one.")
    decision = DecisionLog().events(P)[-1]
    assert "was rejected" in decision.text and "We send nothing by SMS in phase one." in decision.text and decision.by == CHAT


def test_a_confirm_that_comes_with_words_is_refused_so_the_words_are_not_lost(specs):
    with pytest.raises(SpecReviewError, match="confirm takes no text.*use edit"):
        review_by_number(specs, P, FT, 1, "confirm", "but make it 48 hours")
    assert len(review_items(specs.latest(P, FT))) == 16  # nothing changed


def test_the_store_rules_still_apply_through_chat(specs):
    with pytest.raises(SpecReviewError, match="needs the new text"):
        review_by_number(specs, P, FT, 1, "edit", None)
    with pytest.raises(SpecReviewError, match="unchanged"):
        review_by_number(specs, P, FT, 1, "edit", "Patients arrive on time.")
    with pytest.raises(SpecReviewError, match="must be one of confirm, edit, reject"):
        review_by_number(specs, P, FT, 1, "approve")


def test_a_line_can_be_changed_again_until_the_spec_is_accepted_and_not_after(specs):
    review_by_number(specs, P, FT, 15, "confirm")
    review_by_number(specs, P, FT, 15, "reject")  # the newest review wins
    assert next(i for i in review_items(specs.latest(P, FT), only_open=False) if i.number == 15).status == "rejected"
    for n in range(1, 17):
        if n != 15:
            review_by_number(specs, P, FT, n, "confirm")
    accept_named(specs, P, FT)
    with pytest.raises(SpecReviewError, match="is accepted, so it can't change"):
        review_by_number(specs, P, FT, 15, "confirm")


def test_review_works_on_the_newest_version_only(specs):
    save_spec(specs, P)  # version 2, with nothing reviewed
    review_by_number(specs, P, FT, 1, "confirm")
    assert specs.latest(P, FT).version == 2 and len(review_items(specs.latest(P, FT))) == 15
    assert len(review_items(specs.get(P, FT, 1))) == 16  # version 1 is untouched


# ---- one section's defaults ----------------------------------------------------------------

def test_accepting_a_section_takes_its_defaults_and_nothing_else(specs):
    record, accepted = accept_section(specs, P, FT, "scope")
    assert [i.number for i in accepted] == [2, 3] and {i.status for i in accepted} == {"confirmed"}
    assert pending_by_section(specs) == {"problem_statement": 1, "solution_overview": 2, "solution_details": 9, "evals": 1, "open_items": 1}
    # the decision (15) and the question (16) were never touched
    assert [i.kind for i in review_items(record) if i.kind != "default"] == ["decision", "question"]
    event = [d for d in DecisionLog().events(P) if d.kind == "spec_defaults_accepted"][0]
    assert event.by == CHAT and "2 defaults in scope were accepted together" in event.text


@pytest.mark.parametrize("bad", ["all", "ALL", "scope,evals", "scope evals", "scope and evals", "*", "", "  ", "Scope", "solution", ["scope"], None])
def test_a_call_names_exactly_one_section_and_nothing_else_is_accepted(specs, bad):
    with pytest.raises(SpecReviewError, match="exactly one section"):
        accept_section(specs, P, FT, bad)
    assert len(review_items(specs.latest(P, FT))) == 16  # nothing was accepted


def test_no_call_can_reach_two_sections_so_each_needs_its_own_look(specs):
    accept_section(specs, P, FT, "solution_details")
    left = pending_by_section(specs, "default")
    assert "solution_details" not in left and left == {"problem_statement": 1, "scope": 2, "solution_overview": 2}
    # the tool takes one string, so the only way to accept three sections is three calls, and each shows its own lines
    for section, count in (("problem_statement", 1), ("scope", 2), ("solution_overview", 2)):
        _, accepted = accept_section(specs, P, FT, section)
        assert len(accepted) == count and {i.section for i in accepted} == {section}
    assert pending_by_section(specs) == {"evals": 1, "open_items": 1}  # only the decision and the question are left


def test_a_section_with_no_default_waiting_accepts_nothing(specs):
    accept_section(specs, P, FT, "scope")
    _, again = accept_section(specs, P, FT, "scope")
    assert again == []
    _, none = accept_section(specs, P, FT, "evals")  # its only line is a decision
    assert none == [] and len(review_items(specs.latest(P, FT))) == 14


# ---- accepting the spec --------------------------------------------------------------------

def test_accept_refuses_while_anything_is_open_and_names_every_open_line(specs):
    with pytest.raises(SpecNotAcceptableError) as error:
        accept_named(specs, P, FT)
    message = str(error.value)
    assert "nothing was accepted" in message and "16 lines are still open" in message
    assert "line 15 (decision, Evals): 95% arrive before the visit." in message
    assert "line 16 (question, Open items and dependencies): Who pays for SMS?" in message
    assert "line 1 (default, Problem statement): Patients arrive on time." in message
    assert specs.latest(P, FT).accepted is False


def test_accept_refuses_for_one_open_line_and_says_which(specs):
    for n in range(1, 17):
        if n != 16:
            review_by_number(specs, P, FT, n, "confirm")
    with pytest.raises(SpecNotAcceptableError, match=r"1 line is still open: line 16 \(question"):
        accept_named(specs, P, FT)


def test_a_long_list_is_cut_and_the_rest_counted(specs, monkeypatch):
    monkeypatch.setattr(spec_review, "MAX_NAMED", 3)
    message = open_lines_message(specs.latest(P, FT))
    assert "line 3 (" in message and "line 4 (" not in message and "and 13 more" in message


def test_accept_after_every_line_is_reviewed_records_via_chat(specs):
    for n in range(1, 17):
        review_by_number(specs, P, FT, n, "confirm")
    record = accept_named(specs, P, FT)
    assert record.accepted and record.accepted_by == "via chat"
    accepted = [d for d in DecisionLog().events(P) if d.kind == "spec_accepted"]
    assert len(accepted) == 1 and accepted[0].by == "via chat" and accepted[0].spec_version == 1


def test_accepting_twice_changes_nothing(specs):
    for n in range(1, 17):
        review_by_number(specs, P, FT, n, "confirm")
    first = accept_named(specs, P, FT)
    second = accept_named(specs, P, FT)
    assert second.accepted_at == first.accepted_at


def test_accept_also_names_a_failed_check_after_the_open_lines():
    store = SpecStore()
    save_spec(store, P, extra_checks=[CheckResult(name="citations_exist", passed=False, problems=["T-99 isn't in the project."])])
    with pytest.raises(SpecNotAcceptableError) as error:
        accept_named(store, P, FT)
    assert "(1) 16 lines are still open" in str(error.value) and "(2) Code check citations_exist failed: T-99" in str(error.value)
    for n in range(1, 17):
        review_by_number(store, P, FT, n, "confirm")
    with pytest.raises(SpecNotAcceptableError, match=r"^FT-1 spec version 1 can't be accepted yet.*\(1\) Code check citations_exist failed"):
        accept_named(store, P, FT)

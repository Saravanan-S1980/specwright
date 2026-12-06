"""Session 23, ADR 0032: the design fix loop. Failed code checks go back to the writer, then the checks run again.

The writer is scripted: no key, no network.
"""

import pytest

from app.llm import StructuredOutputError
from app.stages.design import Flow, Message, Screen, SystemCheck, run_code_checks
from app.stages.design_fix import DesignFixes, apply_fixes, build_brief, count_problems, load_prompt, run_fix_loop
from tests.test_design import component, good_message, make_spec, screen_draft, scripted, step


def broken_spec():
    """A good design with two faults a writer can fix: FT-1.S2 has no flow (which also leaves SC-3 unreachable, so three problems),
    and the message names a channel that doesn't exist."""
    spec = make_spec()
    spec.flows = spec.flows[:1]
    spec.messages[0].channel = "pigeon"
    return spec


def the_missing_flow() -> Flow:
    return Flow(story_id="FT-1.S2", steps=[step("SC-1", "Opens the reminder log", "SC-3")])


def the_right_message() -> Message:
    return Message(id="MSG-1", **good_message().model_dump())


def failed_names(spec):
    return [c.name for c in run_code_checks(spec) if not c.passed]


# ---- the pieces ---------------------------------------------------------------------------------

def test_the_fix_prompt_is_a_file_we_ship():
    assert "only the items you changed or added" in load_prompt()
    with pytest.raises(ValueError, match="Unknown prompt"):
        load_prompt("../../etc/passwd")


def test_the_brief_leads_with_the_failed_checks_and_includes_the_whole_design():
    spec = broken_spec()
    failed = [c for c in run_code_checks(spec) if not c.passed]
    brief = build_brief(spec, failed)
    assert brief.index("<failed_checks>") < brief.index("<design>")
    assert "FT-1.S2 has no flow" in brief and "uses channel 'pigeon'" in brief
    for tag in ("<stories>", "<criteria>", "<design_system>", "<channels>"):
        assert tag in brief


def test_apply_fixes_replaces_by_id_adds_new_ones_and_works_on_a_copy():
    spec = make_spec()
    new_screen = Screen(id="SC-9", **screen_draft("Help", ["FT-1.S2"], components=[component()]).model_dump())
    renamed = spec.screens[2].model_copy(update={"name": "Reminder history"})
    fixes = DesignFixes(screens=[renamed, new_screen], flows=[the_missing_flow()], messages=[the_right_message()],
                        behind_the_scenes=[SystemCheck(criterion="FT-1.AC4", how_tested="A new way.")])
    fixed, changed, ignored = apply_fixes(spec, fixes)
    assert [s.name for s in fixed.screens] == ["Home", "Reminder settings", "Reminder history", "Help"]
    assert changed == {"screens": 2, "flows": 1, "messages": 1, "behind_the_scenes": 1} and ignored == []
    assert [f.story_id for f in fixed.flows].count("FT-1.S2") == 1  # the old flow for the story was replaced, not doubled
    assert fixed.behind_the_scenes[0].how_tested == "A new way."
    assert spec.screens[2].name == "Reminder log" and len(spec.screens) == 3  # the original is untouched


def test_a_flow_replaces_every_old_flow_for_its_story_so_a_duplicate_goes_away():
    spec = make_spec()
    spec.flows.append(spec.flows[0].model_copy(deep=True))  # FT-1.S1 now has two flows
    assert any("FT-1.S1 has 2 flows" in p for c in run_code_checks(spec) for p in c.problems)
    fixed, changed, _ = apply_fixes(spec, DesignFixes(flows=[spec.flows[0]]))
    assert [f.story_id for f in fixed.flows] == ["FT-1.S2", "FT-1.S1"] and changed == {"flows": 1}
    assert failed_names(fixed) == []


def test_ids_that_code_did_not_make_are_ignored():
    spec = make_spec()
    odd_screen = spec.screens[0].model_copy(update={"id": "home"})
    odd_message = the_right_message().model_copy(update={"id": "msg one"})
    fixed, changed, ignored = apply_fixes(spec, DesignFixes(screens=[odd_screen], messages=[odd_message]))
    assert changed == {} and ignored == ["screen 'home'", "message 'msg one'"]
    assert [s.id for s in fixed.screens] == ["SC-1", "SC-2", "SC-3"]


def test_the_fixes_schema_has_no_way_to_change_a_story_a_criterion_or_a_surface():
    assert set(DesignFixes.model_fields) == {"screens", "flows", "messages", "behind_the_scenes"}


def test_count_problems_adds_up_every_problem_line():
    assert count_problems(run_code_checks(broken_spec())) == 3  # the missing flow, the bad channel, and SC-3 left unreachable
    assert count_problems(run_code_checks(make_spec())) == 0


# ---- the loop --------------------------------------------------------------------------------------

def test_a_design_that_passes_never_calls_the_writer(monkeypatch):
    seen = scripted(monkeypatch)
    out, _ = run_fix_loop(make_spec())
    assert seen["calls"] == [] and out.fix_rounds == []


def test_one_round_that_fixes_everything_is_kept_and_the_loop_stops(monkeypatch):
    seen = scripted(monkeypatch, fixes=DesignFixes(flows=[the_missing_flow()], messages=[the_right_message()]))
    out, _ = run_fix_loop(broken_spec())
    assert failed_names(out) == [] and len(seen["calls"]) == 1  # no second round: nothing was left to fix
    [round_] = out.fix_rounds
    assert (round_.round, round_.outcome, round_.problems_before, round_.problems_after) == (1, "kept", 3, 0)
    assert round_.failed_checks == ["stories_have_flows", "messages_valid", "screens_reachable"]
    assert any("FT-1.S2 has no flow" in p for p in round_.problems)  # the PM can read what the writer was asked
    assert round_.changed == {"flows": 1, "messages": 1}


def test_a_second_round_finishes_what_the_first_left(monkeypatch):
    seen = scripted(monkeypatch, fixes=[DesignFixes(flows=[the_missing_flow()]), DesignFixes(messages=[the_right_message()])])
    out, _ = run_fix_loop(broken_spec())
    assert [(r.round, r.outcome, r.problems_before, r.problems_after) for r in out.fix_rounds] == [(1, "kept", 3, 1), (2, "kept", 1, 0)]
    assert failed_names(out) == [] and len(seen["calls"]) == 2


def test_the_loop_stops_after_two_rounds_even_if_checks_still_fail(monkeypatch):
    seen = scripted(monkeypatch)  # the writer changes nothing
    out, _ = run_fix_loop(broken_spec())
    assert len(seen["calls"]) == 2 and [r.outcome for r in out.fix_rounds] == ["reverted", "reverted"]
    assert failed_names(out) == ["stories_have_flows", "messages_valid", "screens_reachable"]  # the design is the one we started with
    assert len(run_fix_loop(broken_spec(), max_rounds=1)[0].fix_rounds) == 1


def test_a_round_that_makes_things_worse_is_thrown_away(monkeypatch):
    # The writer "fixes" the flow but breaks a screen the flows depend on: more problems than before.
    worse = DesignFixes(flows=[Flow(story_id="FT-1.S2", steps=[step("SC-1", "Opens the log", "SC-8")])])
    scripted(monkeypatch, fixes=worse)
    before = broken_spec()
    out, _ = run_fix_loop(before, max_rounds=1)
    [round_] = out.fix_rounds
    assert round_.outcome == "reverted" and round_.problems_after >= round_.problems_before
    assert [f.story_id for f in out.flows] == [f.story_id for f in before.flows]  # the bad flow is not in the design


def test_a_writer_that_fails_ends_the_loop_and_is_recorded_without_raising(monkeypatch):
    seen = scripted(monkeypatch, fixes=StructuredOutputError("no valid DesignFixes after 2 attempts"))
    out, _ = run_fix_loop(broken_spec())
    assert len(seen["calls"]) == 1  # no point asking again after a failure
    [round_] = out.fix_rounds
    assert round_.outcome == "writer_error" and "no valid DesignFixes" in round_.error and round_.problems_after == round_.problems_before


def test_zero_rounds_means_the_loop_does_nothing(monkeypatch):
    seen = scripted(monkeypatch)
    out, _ = run_fix_loop(broken_spec(), max_rounds=0)
    assert seen["calls"] == [] and out.fix_rounds == []


def test_the_loop_never_touches_the_callers_design_or_the_stories_and_criteria(monkeypatch):
    scripted(monkeypatch, fixes=DesignFixes(flows=[the_missing_flow()], messages=[the_right_message()]))
    spec = broken_spec()
    out, _ = run_fix_loop(spec)
    assert len(spec.flows) == 1 and spec.messages[0].channel == "pigeon" and spec.fix_rounds == []
    assert out.stories == spec.stories and out.criteria == spec.criteria


# ---- critic flags go back to the writer the same way as failed checks ----------------------------------

from app.agents.design_critic import DesignReport, DesignReview, Finding  # noqa: E402


def report_of(*flagged, unreviewed=()):
    """A critic report for FT-1 that flags the given criteria (ID -> reason) and leaves `unreviewed` unjudged."""
    findings = [Finding(criterion=c, satisfiable=False, reason=r, text=f"Words of {c}") for c, r in dict(flagged).items()]
    return DesignReport(reviews=[DesignReview(feature_id="FT-1", outcome="review", findings=findings, unreviewed=list(unreviewed))])


class ScriptedCritic:
    """Stands in for review_design: answers one report per call (the last one repeats) and counts the calls."""

    def __init__(self, *reports):
        self.reports, self.calls = list(reports), 0

    def __call__(self, spec):
        self.calls += 1
        return self.reports[min(self.calls, len(self.reports)) - 1]


def flow_with_policy_edit() -> Flow:
    """FT-1.S2's flow, now with the step the critic said was missing."""
    return Flow(story_id="FT-1.S2", steps=[step("SC-1", "Opens the reminder log", "SC-3"),
                                           step("SC-3", "Edits the reminder phone number and saves", "SC-3", "success")])


def test_a_critic_flag_is_sent_to_the_writer_like_a_failed_check(monkeypatch):
    seen = scripted(monkeypatch, fixes=DesignFixes(flows=[flow_with_policy_edit()]))
    critic = ScriptedCritic(report_of(("FT-1.AC2", "No step edits the number and saves.")), report_of())
    out, report = run_fix_loop(make_spec(), review=critic)
    brief = seen["calls"][0]["user"]
    assert "<critic_flags>" in brief and '"criterion": "FT-1.AC2"' in brief and "No step edits the number and saves." in brief
    assert '"surface": "screen"' in brief.split("<critic_flags>")[1].split("</critic_flags>")[0]
    [round_] = out.fix_rounds
    assert (round_.outcome, round_.problems_before, round_.problems_after, round_.critic_before, round_.critic_after) == ("kept", 1, 0, 1, 0)
    assert round_.flagged == ["FT-1.AC2"] and round_.failed_checks == []
    assert round_.problems == ["FT-1.AC2 (critic): No step edits the number and saves."]
    assert critic.calls == 2 and report.flagged == []  # one review before the round and one on the candidate
    assert [s.action for s in out.flows[-1].steps][-1] == "Edits the reminder phone number and saves"


def test_the_report_returned_is_for_the_design_that_is_kept_not_a_discarded_candidate(monkeypatch):
    scripted(monkeypatch, fixes=DesignFixes(flows=[flow_with_policy_edit()]))
    before, worse = report_of(("FT-1.AC2", "Missing.")), report_of(("FT-1.AC2", "Still missing."), ("FT-1.AC1", "Now broken."))
    out, report = run_fix_loop(make_spec(), review=ScriptedCritic(before, worse), max_rounds=1)
    assert out.fix_rounds[0].outcome == "reverted" and out.fix_rounds[0].problems_after == 2
    assert [f.reason for f in report.flagged] == ["Missing."]  # the critic's view of the design we kept


def test_a_round_that_changes_nothing_does_not_pay_for_another_review(monkeypatch):
    scripted(monkeypatch)  # the writer answers "no changes"
    critic = ScriptedCritic(report_of(("FT-1.AC2", "Missing.")))
    out, report = run_fix_loop(make_spec(), review=critic)
    assert [r.outcome for r in out.fix_rounds] == ["reverted", "reverted"]
    assert critic.calls == 1  # the first review only: nothing changed, so there was nothing new to read


def test_a_fix_that_breaks_the_structure_is_reverted_without_asking_the_critic_again(monkeypatch):
    bad = Flow(story_id="FT-1.S2", steps=[step("SC-1", "Opens the log", "SC-8")])  # SC-8 doesn't exist
    scripted(monkeypatch, fixes=DesignFixes(flows=[bad]))
    critic = ScriptedCritic(report_of(("FT-1.AC2", "Missing.")), report_of())  # the critic would say "all good"
    out, report = run_fix_loop(make_spec(), review=critic, max_rounds=1)
    assert out.fix_rounds[0].outcome == "reverted" and critic.calls == 1
    assert [f.reason for f in report.flagged] == ["Missing."]


def test_a_critic_that_could_not_finish_never_makes_a_round_look_better(monkeypatch):
    scripted(monkeypatch, fixes=DesignFixes(flows=[flow_with_policy_edit()]))
    gave_up = report_of(unreviewed=["FT-1.AC1", "FT-1.AC2", "FT-1.AC3"])  # no flags, but nobody judged anything
    out, report = run_fix_loop(make_spec(), review=ScriptedCritic(report_of(("FT-1.AC2", "Missing.")), gave_up), max_rounds=1)
    assert out.fix_rounds[0].outcome == "reverted" and out.fix_rounds[0].critic_after == 3
    assert len(report.flagged) == 1


def test_checks_and_flags_in_the_same_round_are_fixed_together_and_counted_together(monkeypatch):
    scripted(monkeypatch, fixes=DesignFixes(flows=[flow_with_policy_edit()], messages=[the_right_message()]))
    spec = broken_spec()  # 3 check problems, and the critic adds a flag: 4 in all
    critic = ScriptedCritic(report_of(("FT-1.AC2", "Missing.")), report_of())
    out, report = run_fix_loop(spec, review=critic)
    [round_] = out.fix_rounds
    assert (round_.problems_before, round_.problems_after, round_.outcome) == (4, 0, "kept")
    assert round_.failed_checks == ["stories_have_flows", "messages_valid", "screens_reachable"] and round_.flagged == ["FT-1.AC2"]


def test_with_no_flags_and_passing_checks_the_critic_runs_once_and_the_writer_never(monkeypatch):
    seen = scripted(monkeypatch)
    critic = ScriptedCritic(report_of())
    out, report = run_fix_loop(make_spec(), review=critic)
    assert critic.calls == 1 and seen["calls"] == [] and out.fix_rounds == [] and report.flagged == []


def test_without_a_review_function_the_loop_returns_no_report(monkeypatch):
    scripted(monkeypatch)
    out, report = run_fix_loop(make_spec())
    assert report is None and out.fix_rounds == []


def test_the_v2_prompt_tells_the_writer_how_to_use_a_flag_and_v1_is_frozen():
    v2, v1 = load_prompt("design_fix_v2"), load_prompt("design_fix_v1")
    assert "<critic_flags>" in v2 and "Fix a critic flag by adding what is missing" in v2 and "whole** flow" in v2
    assert "critic_flags" not in v1

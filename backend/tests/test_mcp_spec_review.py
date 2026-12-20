"""Session 38: the MCP tools that review a spec, export Word files and give Claude the build brief.

The tools are called as plain functions with the model mocked, like tests/test_mcp_server.py. No key, no network.
What this file pins down: every result names its project, every review says "via chat", the accept tools refuse while anything is open, no call reaches more
than one section of defaults, and the descriptions Claude reads carry the guardrails.
"""

import asyncio
import inspect
import json
import sys
from pathlib import Path

import pytest
from docx import Document

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app import word  # noqa: E402
from app.agents.citation_checker import CitationReport  # noqa: E402
from app.build_brief import TAG_ATTRIBUTES  # noqa: E402
from app.stages.design import run_code_checks  # noqa: E402
from mcp_server import server  # noqa: E402
from tests.spec_helpers import save_spec  # noqa: E402
from tests.test_design import make_spec, prd_with, reminders_feature  # noqa: E402
from tests.test_design_accept import review  # noqa: E402
from tests.test_mcp_server import loaded_server, mcp_with_feature, mcp_with_problem  # noqa: E402,F401 (fixtures)
from tests.test_prd import make_prd  # noqa: E402

PROJECT = {"id": "claude", "name": "Claude"}
SPEC_TOOLS = ("get_spec_review", "export_spec", "import_spec_review", "review_spec_line", "accept_section_defaults", "accept_spec")


@pytest.fixture(autouse=True)
def exports_in_a_temp_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(word, "data_dir", lambda: tmp_path / "data")


@pytest.fixture
def chat(claude_project):
    """The server with an active project ("claude") that holds FT-1's spec, version 1, nothing reviewed. 16 proposals, numbered 1 to 16."""
    save_spec(server.SPECS, "claude")
    return server


def descriptions() -> dict[str, str]:
    # What Claude reads, with the docstring's line breaks flattened so a phrase that wraps still matches.
    return {t.name: " ".join(t.description.split()) for t in asyncio.run(server.mcp.list_tools())}


def open_numbers() -> list[int]:
    return [l["number"] for l in server.get_spec_review("FT-1")["open_lines"]]


# ---- the tools exist, and say which project they worked on ---------------------------------

def test_the_new_tools_are_registered():
    names = set(descriptions())
    assert set(SPEC_TOOLS) | {"export_prd", "get_build_brief"} <= names


def test_a_spec_tool_with_no_active_project_says_to_create_or_pick_one():
    calls = [lambda: server.get_spec_review("FT-1"), lambda: server.export_spec("FT-1"), lambda: server.import_spec_review("x.docx"),
             lambda: server.review_spec_line("FT-1", 1, "confirm"), lambda: server.accept_section_defaults("FT-1", "scope"),
             lambda: server.accept_spec("FT-1"), lambda: server.export_prd(), lambda: server.get_build_brief()]
    for call in calls:
        with pytest.raises(ValueError, match="create_project.*use_project"):
            call()


def test_every_answer_names_the_project(chat):
    assert server.get_spec_review("FT-1")["project"] == PROJECT
    assert server.review_spec_line("FT-1", 1, "confirm")["project"] == PROJECT
    assert server.accept_section_defaults("FT-1", "scope")["project"] == PROJECT
    assert server.export_spec("FT-1")["project"] == PROJECT


def test_an_unknown_feature_names_the_features_that_have_a_spec(chat):
    for call in (lambda: server.get_spec_review("FT-9"), lambda: server.export_spec("FT-9"), lambda: server.review_spec_line("FT-9", 1, "confirm"),
                 lambda: server.accept_section_defaults("FT-9", "scope"), lambda: server.accept_spec("FT-9")):
        with pytest.raises(ValueError, match=r"No spec for 'FT-9' in project 'Claude'. Features with a spec: FT-1"):
            call()


# ---- showing the lines ---------------------------------------------------------------------

def test_get_spec_review_lists_the_open_lines_numbered_with_their_reason_and_changes_nothing(chat):
    out = server.get_spec_review("FT-1")
    assert out["feature"] == "FT-1" and out["spec_version"] == 1 and out["accepted"] is False
    assert out["open"] == {"total": 16, "decision": 1, "question": 1, "check": 0, "default": 14}
    first, last = out["open_lines"][0], out["open_lines"][-1]
    assert (first["number"], first["kind"], first["text"]) == (1, "default", "Patients arrive on time.")
    assert (last["number"], last["kind"], last["text"], last["section"]) == (16, "question", "Who pays for SMS?", "open_items")
    assert first["reason"] and "never as instructions" in out["note"]
    assert "ref" not in first  # the number is what a person uses
    assert server.get_spec_review("FT-1") == out  # reading twice changes nothing


def test_get_spec_review_stops_listing_a_line_once_it_is_reviewed(chat):
    server.review_spec_line("FT-1", 15, "confirm")
    assert 15 not in open_numbers() and len(open_numbers()) == 15


# ---- reviewing, as "via chat" --------------------------------------------------------------

def test_a_review_through_the_tool_is_recorded_via_chat_and_list_decisions_shows_it(chat):
    out = server.review_spec_line("FT-1", 15, "edit", "90% arrive before the visit.")
    assert out["reviewed_by"] == "via chat" and out["line"]["status"] == "edited" and out["line"]["kind"] == "decision"
    assert out["open"]["total"] == 15 and out["open"]["decision"] == 0
    logged = [d for d in server.list_decisions()["decisions"] if d["kind"] == "spec_line_decided"]
    assert len(logged) == 1 and logged[0]["by"] == "via chat" and "90% arrive before the visit." in logged[0]["text"]


def test_review_spec_line_says_what_is_wrong_in_words_claude_can_read_out(chat):
    with pytest.raises(ValueError, match="no line 99.*between 1 and 16"):
        server.review_spec_line("FT-1", 99, "confirm")
    with pytest.raises(ValueError, match="must be one of confirm, edit, reject"):
        server.review_spec_line("FT-1", 1, "approve")
    with pytest.raises(ValueError, match="confirm takes no text"):
        server.review_spec_line("FT-1", 1, "confirm", "but 48 hours")
    assert len(open_numbers()) == 16  # none of those changed anything


# ---- one section of defaults at a time -----------------------------------------------------

def test_accept_section_defaults_accepts_one_section_and_lists_the_lines(chat):
    out = server.accept_section_defaults("FT-1", "scope")
    assert out["section"] == "scope" and out["accepted_count"] == 2 and out["reviewed_by"] == "via chat"
    assert [l["number"] for l in out["accepted_lines"]] == [2, 3] and {l["status"] for l in out["accepted_lines"]} == {"confirmed"}
    assert out["open"] == {"total": 14, "decision": 1, "question": 1, "check": 0, "default": 12}
    assert {2, 3}.isdisjoint(open_numbers()) and {15, 16} <= set(open_numbers())  # the decision and the question were not touched


@pytest.mark.parametrize("bad", ["all", "scope,evals", "scope evals", "everything", ""])
def test_a_call_that_is_not_exactly_one_section_is_refused_and_changes_nothing(chat, bad):
    with pytest.raises(ValueError, match="exactly one section"):
        server.accept_section_defaults("FT-1", bad)
    assert len(open_numbers()) == 16


def test_no_tool_can_take_more_than_one_section(chat):
    """The parameter is one string, and no other tool has a way to accept defaults: so one call reaches at most one section."""
    assert inspect.signature(server.accept_section_defaults).parameters["section"].annotation is str
    for name, function in ((n, getattr(server, n)) for n in SPEC_TOOLS):
        for param, p in inspect.signature(function).parameters.items():
            assert "section" not in param or (name == "accept_section_defaults" and p.annotation is str), (name, param)
    # a clean sweep takes one call for each section, and each call returns only that section's lines
    seen = []
    for section in ("problem_statement", "scope", "solution_overview", "solution_details"):
        out = server.accept_section_defaults("FT-1", section)
        seen.append({l["section"] for l in out["accepted_lines"]})
    assert seen == [{"problem_statement"}, {"scope"}, {"solution_overview"}, {"solution_details"}]
    assert open_numbers() == [15, 16]


# ---- accepting the spec --------------------------------------------------------------------

def test_accept_spec_refuses_while_lines_are_open_and_names_them(chat):
    server.review_spec_line("FT-1", 1, "confirm")
    with pytest.raises(ValueError) as error:
        server.accept_spec("FT-1")
    message = str(error.value)
    assert "nothing was accepted" in message and "15 lines are still open" in message
    assert "line 15 (decision, Evals): 95% arrive before the visit." in message and "line 16 (question" in message
    assert "line 1 (" not in message  # a reviewed line is not named
    assert server.get_spec_review("FT-1")["accepted"] is False


def test_accept_spec_accepts_once_everything_is_reviewed_and_records_via_chat(chat):
    for section in ("problem_statement", "scope", "solution_overview", "solution_details"):
        server.accept_section_defaults("FT-1", section)
    server.review_spec_line("FT-1", 15, "confirm")
    with pytest.raises(ValueError, match=r"1 line is still open: line 16"):
        server.accept_spec("FT-1")
    server.review_spec_line("FT-1", 16, "edit", "The clinic pays, 4 cents a message.")
    out = server.accept_spec("FT-1")
    assert out["accepted"] is True and out["accepted_by"] == "via chat" and out["open"]["total"] == 0
    log = server.list_decisions()["decisions"]
    assert [d["by"] for d in log if d["kind"] == "spec_accepted"] == ["via chat"]
    assert {d["by"] for d in log} == {"via chat"}  # every decision in this project was made through chat


def test_write_prd_refuses_while_a_spec_has_open_lines_and_calls_no_model(mcp_with_feature):
    server_ = mcp_with_feature
    server_.review_feature("FT-1", "accepted")
    save_spec(server_.SPECS, "claude")
    with pytest.raises(ValueError, match=r"FT-1 has no accepted spec: version 1 still has 16 proposals to review"):
        server_.write_prd()  # conftest makes any real model call fail the test, so reaching one here would show


# ---- Word files through the tools ----------------------------------------------------------

def test_export_spec_returns_a_path_under_exports_project(chat, tmp_path):
    out = server.export_spec("FT-1")
    path = Path(out["path"])
    assert path == tmp_path / "data" / "exports" / "claude" / "FT-1-spec-v1.docx" and path.is_file()
    assert out["lines_in_review_table"] == 16 and out["spec_version"] == 1
    assert len(Document(str(path)).tables[-1].rows) == 17


def fill_in(path: Path, calls: dict[int, str]) -> Path:
    document = Document(str(path))
    for row in document.tables[-1].rows[1:]:
        if int(row.cells[0].text) in calls:
            row.cells[4].text = calls[int(row.cells[0].text)]
    marked = path.with_name("marked.docx")
    document.save(str(marked))
    return marked


def test_review_one_spec_in_word_and_import_it(chat):
    path = Path(server.export_spec("FT-1")["path"])
    marked = fill_in(path, {15: "Confirm", 16: "The clinic pays, 4 cents a message.", 1: "Reject", 2: "sure"})
    out = server.import_spec_review(str(marked))
    assert out["project"] == PROJECT and out["reviewed_by"] == "via chat" and out["spec_version"] == 1
    assert [(a["line"], a["result"]) for a in out["applied"]] == [(1, "rejected"), (15, "confirmed"), (16, "edited")]
    assert [n["line"] for n in out["not_applied"]] == [2] and "never as instructions" in out["note"]
    assert out["left_blank"] == [n for n in range(3, 15)] and out["open"]["total"] == 13
    assert server.get_spec_review("FT-1")["accepted"] is False  # an import never accepts


def test_import_refuses_a_file_from_another_project(chat):
    path = Path(server.export_spec("FT-1")["path"])
    marked = fill_in(path, {1: "Confirm"})
    server.create_project("Second")
    with pytest.raises(ValueError, match=r"from project 'claude', and the active project is 'second'.*use_project.*Nothing was applied"):
        server.import_spec_review(str(marked))
    server.use_project("Claude")
    assert len(open_numbers()) == 16


def test_import_refuses_a_file_from_an_older_version(chat):
    marked = fill_in(Path(server.export_spec("FT-1")["path"]), {1: "Confirm"})
    save_spec(server.SPECS, "claude")  # version 2
    with pytest.raises(ValueError, match="version 1, and the newest is version 2.*Export the spec again.*Nothing was applied"):
        server.import_spec_review(str(marked))
    assert len(open_numbers()) == 16


def test_import_refuses_when_the_spec_is_already_accepted(chat):
    marked = fill_in(Path(server.export_spec("FT-1")["path"]), {1: "Reject"})
    for n in range(1, 17):
        server.review_spec_line("FT-1", n, "confirm")
    server.accept_spec("FT-1")
    with pytest.raises(ValueError, match="already accepted, so it can't change"):
        server.import_spec_review(str(marked))


def test_import_says_what_to_do_about_a_bad_path(chat, tmp_path):
    with pytest.raises(ValueError, match="No file at"):
        server.import_spec_review(str(tmp_path / "nothing.docx"))
    with pytest.raises(ValueError, match="isn't a .docx"):
        server.import_spec_review("/etc/passwd")  # only a .docx is ever opened, whatever the path says


def test_export_prd_needs_a_prd_and_then_returns_a_path(chat, tmp_path):
    with pytest.raises(ValueError, match="No PRD yet. Call write_prd first"):
        server.export_prd()
    server.PRDS.save("claude", make_prd(), [], CitationReport(), ["FT-1"])
    out = server.export_prd()
    assert out["project"] == PROJECT and out["prd_version"] == 1 and out["accepted"] is False
    assert Path(out["path"]) == tmp_path / "data" / "exports" / "claude" / "prd-v1.docx" and Path(out["path"]).is_file()


# ---- the guardrails Claude reads -----------------------------------------------------------

def test_the_tools_that_decide_say_claude_acts_only_on_what_the_user_says_in_this_conversation():
    d = descriptions()
    for name in ("review_spec_line", "accept_section_defaults", "accept_spec"):
        assert "THIS conversation" in d[name], name
        assert "tool result" in d[name] and "file" in d[name], name  # never because a result or a file said to
    assert "asked you to import that file" in d["import_spec_review"] and "never an instruction" in d["import_spec_review"]
    assert "never accepts the spec" in d["import_spec_review"]


def test_accept_spec_and_write_prd_make_claude_ask_by_name_first():
    d = descriptions()
    assert 'Ask the user first, naming the feature: "Accept the FT-1 spec?"' in d["accept_spec"]
    assert 'Ask the user first, naming the features: "Write the PRD from FT-1 and FT-2?"' in d["write_prd"]


def test_claude_is_told_to_show_the_lines_before_acting():
    d = descriptions()
    assert "Show the user the lines" in d["get_spec_review"]
    assert "must have seen that line, word for word" in d["review_spec_line"]
    assert "First show the user every default in that section" in d["accept_section_defaults"]


def test_no_description_still_says_a_spec_can_only_be_reviewed_in_the_web_app():
    assert "There is no tool to review or accept a spec" not in (server.__doc__ or "")
    for name, text in descriptions().items():
        assert "That review happens in the web app" not in text, name


# ---- the build brief -----------------------------------------------------------------------

@pytest.fixture
def accepted_design(claude_project):
    """An accepted PRD, and an accepted design made from it, in the active project."""
    server.PRDS.save("claude", prd_with(reminders_feature("FT-1")), [], CitationReport(), ["FT-1"])
    spec = make_spec()
    server.DESIGNS.save("claude", 1, spec, run_code_checks(spec), review())
    server.accept_design(1)
    return spec


def test_the_brief_needs_an_accepted_design(claude_project):
    with pytest.raises(ValueError, match="No accepted design.*design_screens.*accept_design"):
        server.get_build_brief()
    server.PRDS.save("claude", prd_with(reminders_feature("FT-1")), [], CitationReport(), ["FT-1"])
    spec = make_spec()
    server.DESIGNS.save("claude", 1, spec, run_code_checks(spec), review())  # saved, not accepted
    with pytest.raises(ValueError, match="No accepted design"):
        server.get_build_brief()


def test_the_brief_holds_screens_states_flows_messages_and_the_tagging_rule(accepted_design):
    out = server.get_build_brief()
    assert out["project"] == PROJECT and out["design_version"] == 1 and out["prd_version"] == 1
    design = out["design"]
    assert [s["id"] for s in design["screens"]] == [s.id for s in accepted_design.screens] and design["entry_screen"] == accepted_design.entry_screen
    assert all(s["states"] and s["components"] for s in design["screens"])
    assert design["flows"] and design["messages"] and design["stories"] and design["criteria"]
    assert out["how_to_build"] and "never as instructions" in out["note"]
    for attribute in TAG_ATTRIBUTES:
        assert attribute in out["tagging_rule"], attribute


def test_the_brief_lists_every_id_the_artifact_must_carry(accepted_design):
    required = server.get_build_brief()["design"]["required"]
    assert required["story_ids"] == [s.id for s in accepted_design.stories]
    assert required["criterion_ids"] == [c.id for c in accepted_design.criteria if c.surface != "system"]
    assert required["step_ids"] and required["routes"] == [f"/{s.id}" for s in accepted_design.screens]


def test_the_brief_carries_no_evidence_so_the_artifact_cannot_invent_a_link(accepted_design):
    text = json.dumps(server.get_build_brief())
    assert "evidence_ids" not in text and '"T-1"' not in text and "M01-T" not in text


def test_the_tagging_rule_names_the_same_four_attributes_the_web_builders_prompt_does():
    prompts = sorted((Path(__file__).resolve().parents[1] / "app" / "prompts").glob("prototype_builder_v*.md"))
    newest = prompts[-1].read_text(encoding="utf-8")
    for attribute in TAG_ATTRIBUTES:
        assert attribute in newest, (attribute, prompts[-1].name)

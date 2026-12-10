"""Which project the MCP tools work on (Session 37, ADR 0051). No model, no network."""

import pytest

from app.active_project import (
    ActiveProject, NoActiveProjectError, ProjectNameTakenError, UnknownProjectNameError,
)
from app.db import Database, database
from app.projects import ProjectNameError, ProjectStore
from app.schemas import SourceType
from app.store import EvidenceStore
from app.ingest.intake import commit_upload, parse_upload

INTERVIEW = b"Interviewer: Hi?\nMaya: I type the insurance number twice.\n"


def fresh() -> ActiveProject:
    """What the server builds when it starts. A second one on the same database is a restart."""
    return ActiveProject()


def test_nothing_is_active_until_a_project_is_made_or_picked():
    with pytest.raises(NoActiveProjectError, match="create_project.*use_project"):
        fresh().current()


def test_creating_a_project_makes_it_the_active_one():
    made = fresh().create("  Refund   requests ")
    assert made.name == "Refund requests" and made.id == "refund-requests"
    assert fresh().current().id == "refund-requests"


def test_the_active_project_survives_a_restart():
    fresh().create("Alpha")
    fresh().create("Beta")
    assert fresh().current().name == "Beta"
    assert fresh().use("alpha").name == "Alpha"  # case doesn't matter
    assert fresh().current().name == "Alpha"  # a brand new object, as after a restart, still knows


def test_use_project_takes_a_name_or_an_id_and_names_the_choices_when_wrong():
    fresh().create("Alpha")
    assert fresh().use("Alpha").id == "alpha"
    assert fresh().use("alpha").id == "alpha"
    with pytest.raises(UnknownProjectNameError, match="No project called 'Gamma'.*'Alpha'"):
        fresh().use("Gamma")


def test_a_wrong_name_leaves_the_active_project_where_it_was():
    fresh().create("Alpha")
    with pytest.raises(UnknownProjectNameError):
        fresh().use("Nope")
    assert fresh().current().name == "Alpha"


def test_two_projects_cant_share_a_name_so_use_project_is_never_a_guess():
    fresh().create("Alpha")
    with pytest.raises(ProjectNameTakenError, match="use_project"):
        fresh().create("  ALPHA ")
    with pytest.raises(ProjectNameError):
        fresh().create("   ")


def test_a_name_two_projects_already_share_is_refused_with_their_ids():
    # The web app allows two projects with one name. The tools won't guess between them.
    ProjectStore().create("Same")
    ProjectStore().create("Same")
    with pytest.raises(UnknownProjectNameError, match="same, same-2"):
        fresh().use("Same")
    assert fresh().use("same-2").id == "same-2"  # the ID is unambiguous


def test_a_project_deleted_behind_our_back_is_not_silently_replaced():
    fresh().create("Alpha")
    # Point at a database that has no such project, like opening a different data folder.
    other = Database(f"sqlite:///{database.url.removeprefix('sqlite:///')}.other")
    active = ActiveProject(ProjectStore(other), other)
    with pytest.raises(NoActiveProjectError, match="No project is active"):
        active.current()
    other.dispose()


# ---- the data that was there before projects ----

def load_old_data(project_id: str = "claude") -> None:
    store = EvidenceStore()
    digest, index, items = parse_upload(store, project_id, "maya.txt", INTERVIEW, SourceType.interview)
    commit_upload(store, project_id, "maya.txt", SourceType.interview, digest, index, items, INTERVIEW)


def test_old_data_becomes_a_project_called_default_and_is_not_picked_for_you():
    load_old_data()  # what the server wrote when it had one project, with the ID "claude"
    active = fresh()
    listed = {p.name: p for p in active.list()}
    assert listed["default"].id == "claude" and listed["default"].files == 1
    with pytest.raises(NoActiveProjectError):  # it exists, but nobody chose it
        active.current()
    assert active.use("default").id == "claude"
    assert fresh().current().name == "default"


def test_adopting_the_old_project_twice_changes_nothing():
    load_old_data()
    first = [(p.id, p.name) for p in fresh().list()]
    assert first == [(p.id, p.name) for p in fresh().list()] == [("claude", "default")]


def test_a_project_called_claude_with_no_files_is_left_alone():
    ProjectStore().create("Claude")
    assert [p.name for p in fresh().list()] == ["Claude"]


def test_old_data_keeps_its_id_when_default_is_already_a_name():
    ProjectStore().create("Default")
    load_old_data()
    assert sorted(p.name for p in fresh().list()) == ["Default", "claude"]


def test_a_new_project_can_not_take_the_name_default_while_old_data_has_it():
    load_old_data()
    with pytest.raises(ProjectNameTakenError):
        fresh().create("default")

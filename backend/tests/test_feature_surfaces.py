"""Session 23, ADR 0032: a person's ruling on where a criterion happens is saved on the feature, with history."""

import pytest

from app.db import Database, FeatureRow
from app.features import FeatureEditError, FeatureStore
from app.schemas import FeatureStatus
from tests.test_design import reminders_feature


@pytest.fixture
def store(tmp_path):
    store = FeatureStore(Database(f"sqlite:///{tmp_path}/features.db"))
    with store.db.begin() as s:
        for fid in ("FT-1", "FT-2"):
            f = reminders_feature(fid, surfaces=False).model_copy(update={"status": FeatureStatus.accepted})
            s.add(FeatureRow(project_id="demo", id=fid, list_version=1, status="accepted", data=f.model_dump(mode="json")))
    return store


def surfaces(store, fid):
    return [c.surface for c in store.get("demo", fid).acceptance_criteria]


def test_a_ruling_sets_the_surface_and_leaves_every_other_criterion_alone(store):
    store.set_surfaces("demo", {"FT-1.AC3": "message", "FT-1.AC4": "system"}, changed_by="owner")
    assert surfaces(store, "FT-1") == [None, None, "message", "system"]
    assert surfaces(store, "FT-2") == [None] * 4
    feature = store.get("demo", "FT-1")
    assert feature.status is FeatureStatus.accepted  # a ruling is not a re-review
    assert [c.then for c in feature.acceptance_criteria][0] == "the settings screen shows Saved"  # words untouched


def test_the_ruling_is_in_the_edit_history_with_who_and_the_old_and_new_lists(store):
    store.set_surfaces("demo", {"FT-1.AC3": "message", "FT-1.AC4": "system"}, changed_by="owner")
    [entry] = store.history("demo", "FT-1")
    assert (entry.field, entry.changed_by) == ("acceptance_criteria", "owner")
    assert [c["surface"] for c in entry.old_value] == [None] * 4
    assert [c["surface"] for c in entry.new_value] == [None, None, "message", "system"]
    assert store.history("demo", "FT-2") == []  # a feature with no ruling has no history row


def test_rulings_on_two_features_make_one_history_row_each(store):
    saved = store.set_surfaces("demo", {"FT-1.AC1": "screen", "FT-2.AC2": "screen", "FT-2.AC4": "system"}, changed_by="owner")
    assert [f.id for f in saved] == ["FT-1", "FT-2"]
    assert len(store.history("demo", "FT-1")) == len(store.history("demo", "FT-2")) == 1


def test_a_ruling_that_changes_nothing_writes_no_history(store):
    store.set_surfaces("demo", {"FT-1.AC1": "screen"}, changed_by="owner")
    store.set_surfaces("demo", {"FT-1.AC1": "screen"}, changed_by="owner")
    assert len(store.history("demo", "FT-1")) == 1


def test_a_later_ruling_overwrites_the_earlier_one_and_both_are_in_the_history(store):
    store.set_surfaces("demo", {"FT-1.AC3": "system"}, changed_by="owner")
    store.set_surfaces("demo", {"FT-1.AC3": "message"}, changed_by="owner")
    assert surfaces(store, "FT-1")[2] == "message"
    assert [e.new_value[2]["surface"] for e in store.history("demo", "FT-1")] == ["system", "message"]


@pytest.mark.parametrize("rulings, message", [
    ({"FT-1.AC9": "screen"}, "no FT-1.AC9"),
    ({"FT-1.AC0": "screen"}, "no FT-1.AC0"),
    ({"FT-1.S1": "screen"}, "isn't a criterion ID"),
    ({"AC1": "screen"}, "isn't a criterion ID"),
    ({"FT-1.AC1": "banner"}, "surface must be one of screen, message, system"),
])
def test_a_bad_ruling_is_refused(store, rulings, message):
    with pytest.raises(FeatureEditError, match=message):
        store.set_surfaces("demo", rulings, changed_by="owner")


def test_one_bad_ruling_saves_none_of_them(store):
    with pytest.raises(FeatureEditError):
        store.set_surfaces("demo", {"FT-1.AC1": "screen", "FT-2.AC9": "screen"}, changed_by="owner")
    assert surfaces(store, "FT-1") == [None] * 4 and store.history("demo", "FT-1") == []


def test_an_unknown_feature_is_a_not_found(store):
    with pytest.raises(KeyError):
        store.set_surfaces("demo", {"FT-7.AC1": "screen"}, changed_by="owner")

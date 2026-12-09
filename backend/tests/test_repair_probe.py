"""Session 28: the live repair test's planting helpers (evals/run_repair_probe.py). No key, no agent: the planting is plain file edits."""

import asyncio
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "evals"))

import run_repair_probe as rp  # noqa: E402
from app.agents import prototype_builder as pb  # noqa: E402
from tests.test_design import make_spec  # noqa: E402


def folder(tmp_path, main=True):
    (tmp_path / "src").mkdir()
    if main:
        (tmp_path / "src" / "main.tsx").write_text("import './index.css';\n")
    (tmp_path / "src" / "App.tsx").write_text('<li data-ac="FT-1.AC1 FT-1.AC2">a</li><li data-ac="FT-1.AC3">b</li><li data-ac="FT-1.AC4">c</li><i data-ac="FT-1.AC4"/>')
    steps = lambda n, screen: [{"id": f"s{screen}{i}", "screen": screen} for i in range(n)]  # noqa: E731
    (tmp_path / "design.json").write_text(json.dumps({"flows": [{"story_id": "x", "steps": steps(2, "SC-1") + steps(7, "SC-4"), "branches": [{"steps": steps(1, "SC-1")}]}]}))
    return tmp_path


def test_the_modal_goes_on_the_screen_with_about_six_steps_so_it_covers_a_handful_like_the_real_one_did(tmp_path):
    design = json.loads((folder(tmp_path) / "design.json").read_text())
    assert rp.modal_screen(design) == ("SC-4", 7)  # SC-1 has 3, SC-4 has 7: 7 is nearer six than 3 is


def test_the_planted_modal_opens_on_load_on_that_screen_only_and_can_be_closed(tmp_path):
    rp.plant_modal(folder(tmp_path), "SC-4")
    text = (tmp_path / "src" / "main.tsx").read_text()
    assert 'location.hash.startsWith("#/SC-4")' in text and "fixed inset-0" in text and "setTimeout(plantedModal, 0)" in text and "planted-ok" in text
    assert "fetch" not in text and "http" not in text  # the planted code must not trip the no-network check itself


def test_two_criteria_are_taken_out_of_the_only_tag_that_carries_them(tmp_path):
    root = folder(tmp_path)
    removed = rp.remove_two_criteria(root, ["FT-1.AC1", "FT-1.AC2", "FT-1.AC3", "FT-1.AC4"])  # AC4 is in two tags, so it is skipped
    assert removed == ["FT-1.AC1", "FT-1.AC2"]
    text = (root / "src" / "App.tsx").read_text()
    assert 'data-ac=""' in text and "FT-1.AC1" not in text and "FT-1.AC2" not in text and 'data-ac="FT-1.AC3"' in text and text.count('data-ac="FT-1.AC4"') == 2


def test_it_says_so_when_there_are_not_two_criteria_to_remove_cleanly(tmp_path):
    root = folder(tmp_path)
    with pytest.raises(RuntimeError, match="Only 1 criteria"):
        rp.remove_two_criteria(root, ["FT-1.AC3", "FT-1.AC4"])


def test_without_a_main_file_there_is_nowhere_to_plant_the_modal(tmp_path):
    with pytest.raises(FileNotFoundError, match="main.tsx"):
        rp.plant_modal(folder(tmp_path, main=False), "SC-4")


def test_the_code_checks_see_exactly_the_criteria_that_were_removed(tmp_path):
    spec = make_spec()
    ids = pb.required_ids(spec)["criterion_ids"]
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "App.tsx").write_text("\n".join(f'<li data-ac="{c}"/>' for c in ids))
    removed = rp.remove_two_criteria(tmp_path, ids)
    missing = pb.missing_tags(spec, pb.read_sources(tmp_path))[1]
    assert missing == removed and len(missing) == 2


def test_the_real_harness_is_broken_only_after_its_first_call_ends(tmp_path, monkeypatch):
    events = []
    monkeypatch.setattr(rp, "plant_failures", lambda out, spec: events.append("planted") or {"modal_screen": "SC-4"})

    async def real_query(*, prompt, options):
        events.append(f"start {prompt}")
        yield "message"
        events.append(f"end {prompt}")

    async def drive():
        planted: dict = {}
        run = rp.sabotaging(real_query, tmp_path, None, planted)
        for prompt in ("build", "repair"):
            async for _ in run(prompt=prompt, options=None):
                pass
        return planted

    planted = asyncio.run(drive())
    assert events == ["start build", "end build", "planted", "start repair", "end repair"] and planted == {"modal_screen": "SC-4"}  # once, after the build

"""Scripted models that replay saved CareSlot eval runs. No key, no network. Session 24.

The web app's end-to-end tests click through the whole path (upload, problems, features, PRD, design) against
the real FastAPI app. Nothing here is a made-up answer: every model reply is read from a result the real models
wrote earlier and the repo already holds.

| Stage                  | Replays                                                                    |
| ---------------------- | -------------------------------------------------------------------------- |
| classify               | the file's type from the dataset manifest                                  |
| synthesize             | `evals/datasets/define_v1/problems.json` (the 13 problems of the v4 run)   |
| problem critic         | `problem_review` of each feature in the saved define run                   |
| define                 | the saved define run's features (`define_v2`, 13 features)                 |
| feature critic         | `review` of each feature in that run                                       |
| PRD writer             | run 1 of the saved PRD eval (after its fix loop)                           |
| citation checker       | says every sentence is supported (the saved run ended at 94 of 94)         |
| flagged PRD (opt-in)   | the PRD as first written, with the one sentence the real checker flagged   |
| spec writer            | run 1 of the saved Specify eval, as the writer left it (specify_v3)        |
| spec lines the checker rejects | the 3 lines the real checker rejected in that run, with its reasons |
| design writer          | the saved design run: surfaces, screens, messages, notes, flows            |
| design critic          | the saved design run's findings (it ended with 0 flagged)                  |
| prototype builder      | a saved real build: its built files and its report (Session 27)            |

The agents (the critic, the feature critic, the checker, the design critic) run their real loops: the replay only
answers `call_with_tools` with a tool call, then a submit. So the code that checks an answer still runs.

**Flagged mode.** `replay.flag_prd = True` makes the next PRDs come out as the saved run wrote them *before* its fix
loop, and makes the checker flag the first sentence it really flagged ("The support log shows about one in five
reminders...", with its real reason). The fix loop is switched off while the mode is on, which is what
`SPECWRIGHT_PRD_FIX_ROUNDS=0` does in the real product, so the flag stays: that PRD can't be accepted. (With the loop on, the
last pass would move that sentence to Choices to confirm, ADR 0037, and nothing would be left to block on.)

Use `install(setattr)`: pass `monkeypatch.setattr` in a test, or plain `setattr` in the launcher.
"""

import json
import re
import shutil
from pathlib import Path
from types import SimpleNamespace
from typing import Callable

from app.llm import ToolTurn
from app.schemas import FeatureDraft, Problem, ProblemList
from app.stages.classify import Classification
from app.stages.prd_fix import CorrectionSet
from app.stages.design import FlowSet, ScreenDraft, MessageDraft, ScreenInventory, SurfaceItem, SurfaceSet, SystemCheck
from app.stages.prd import PrdDraft
from app.stages.specify import (
    DataFieldDraft, DraftLine, EvalCaseDraft, FeatureSpec, FlowDraft, MetricDraft, SECTIONS as SPEC_SECTIONS, SpecDraft,
)

REPO = Path(__file__).resolve().parents[3]  # backend/app/demo/replay.py -> the repo root
DATASET = REPO / "evals/datasets/clinic_mixed_v1.1"
PROBLEMS = REPO / "evals/datasets/define_v1/problems.json"
DEFINE_RUN = REPO / "evals/results/2026-12-02T02-13-28Z_define_v1_define_v2_claude-sonnet-5-5.json"
PRD_RUN = REPO / "evals/results/2026-12-06T14-29-56Z_prd_v1_prd_v1_claude-sonnet-5-5.json"
PROTOTYPE_BUILD = REPO / "backend/tests/fixtures/prototype_build"  # the built files and report of a real builder run
DESIGN_RUN = REPO / "evals/results/2026-12-06T16-18-07Z_design_v1_design_v2_claude-sonnet-5-5.json"
SPECIFY_RUN = REPO / "evals/results/2026-12-09T12-14-56Z_prd_v1_specify_v3_claude-sonnet-5-5_specify.json"  # Session 33: the specs of the five accepted features

# The features the saved PRD and design runs were written from. A project that accepts these five gets the saved PRD.
ACCEPTED = ["FT-1", "FT-4", "FT-5", "FT-8", "FT-13"]


def dataset_files() -> list[Path]:
    """The eleven CareSlot files in upload order. The order matters: file numbers are part of the evidence IDs."""
    return sorted((DATASET / "files").iterdir())


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


# ---- fake tool turns ---------------------------------------------------------------------

def _use(call_id: str, name: str, **args):
    return SimpleNamespace(type="tool_use", id=call_id, name=name, input=args)


def _turn(*blocks) -> ToolTurn:
    return ToolTurn(content=list(blocks), stop_reason="tool_use", input_tokens=2000, output_tokens=200,
                    cache_read_tokens=0, cache_write_tokens=0, latency_ms=5)


def _first_message(messages) -> str:
    return messages[0]["content"]


def _tool_results_seen(messages) -> bool:
    """True once the history holds a user turn answering our tool calls: the second turn of every replayed review."""
    return len(messages) > 1


def _json_block(text: str, tag: str) -> dict:
    """The JSON inside <tag ...>...</tag> of a brief. (Briefs HTML-escape '<' and '&', so undo that before reading.)"""
    m = re.search(rf"<{tag}[^>]*>\n(.*?)\n</{tag}>", text, re.S)
    return json.loads(m.group(1).replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&"))


def draft_from_spec(saved: dict) -> SpecDraft:
    """What the model would have sent to produce this saved spec: the reverse of `specify.assemble`.

    The saved spec is what the writer left (before the checker demoted anything). Its open items already carry the `question`
    weight code set, and a model never writes that, so those go back to `default`: `assemble` sets them again.
    """
    spec = FeatureSpec.model_validate(saved)
    ps, sc, ov, sd, ev, oi = spec.problem_statement, spec.scope, spec.solution_overview, spec.solution_details, spec.evals, spec.open_items
    lines: list[DraftLine] = []

    def add(part: str, items) -> None:
        for l in items:
            lines.append(DraftLine(part=part, basis=l.basis, text=l.text, evidence_ids=l.evidence_ids, feature_refs=l.feature_refs,
                                   rationale=l.rationale, weight=l.weight if l.weight in ("decision", "default", "none") else "default"))

    for part, items in (("as_is", ps.as_is), ("challenges", ps.challenges), ("opportunity", ps.opportunity), ("in_scope", sc.in_scope),
                        ("out_of_scope", sc.out_of_scope), ("description", ov.description), ("open_items", oi.open_items),
                        ("dependencies", oi.dependencies)):
        add(part, items)
    for part in ("business_rules", "states_and_transitions", "configuration", "exceptions", "integrations", "permissions_and_audit",
                 "reporting", "non_functional"):
        add(part, getattr(sd, part))
    return SpecDraft(
        lines=lines,
        data=[DataFieldDraft(name=d.name, access=d.access, source=d.source, rationale=d.rationale, weight=d.weight) for d in sd.data],
        flow=FlowDraft(nodes=ov.flow.nodes, edges=ov.flow.edges, rationale=ov.flow.rationale, weight=ov.flow.weight),
        metrics=[MetricDraft(name=m.name, baseline=m.baseline.text if m.baseline else None,
                             baseline_evidence_ids=m.baseline.evidence_ids if m.baseline else [],
                             target=m.target.text if m.target else None, target_rationale=m.target.rationale if m.target else "",
                             target_weight=m.target.weight if m.target else "none") for m in ev.metrics],
        test_cases=[EvalCaseDraft(behaviour=c.behaviour, input=c.input, expected=c.expected, rationale=c.rationale, weight=c.weight)
                    for c in ev.test_cases])


def review_and_accept_spec(client, project_id: str, feature_id: str, spec: dict, by: str = "demo") -> dict:
    """Do what a person does in the Spec tab, through the real routes: confirm every decision, question and check one by one,
    accept the defaults a section at a time, then accept the spec. Returns the accepted spec.

    The public demo's seed and the replay tests use it. It decides nothing but "yes": the demo shows a spec as it looks once reviewed.
    """
    base = f"/projects/{project_id}/features/{feature_id}/spec/{spec['version']}"
    for line in spec["lines"]:
        if line["status"] == "pending" and line["weight"] != "default":
            r = client.post(f"{base}/review", json={"ref": line["ref"], "action": "confirm", "reviewed_by": by})
            assert r.status_code == 200, (line["ref"], r.text)
    for section in SPEC_SECTIONS:
        r = client.post(f"{base}/accept-defaults", json={"section": section, "reviewed_by": by})
        assert r.status_code == 200, (section, r.text)
    r = client.post(f"{base}/accept", json={"accepted_by": by})
    assert r.status_code == 200, r.text
    return r.json()


class Replay:
    def __init__(self) -> None:
        self.problems = _load(PROBLEMS)["problems"]
        define = _load(DEFINE_RUN)
        self.features = {f["id"]: f for f in define["features_full"]}
        prd = _load(PRD_RUN)
        run = prd["runs"][0]
        self.prd_draft = run["prd"]  # after the fix loop
        self.prd_first_draft = run["prd_before"]  # as the writer first wrote it
        flag = run["citations"]["rounds"][0]["corrections"][0]  # the first sentence the real checker flagged
        self.flag_text, self.flag_reason = flag["before"], flag["flag_reason"]
        self.flag_prd = False
        design = _load(DESIGN_RUN)["runs"][0]
        self.design = design["spec"]
        self.design_findings = {f["criterion"]: f for r in design["review"]["reviews"] for f in r["findings"]}
        self.manifest = {f["file"]: f["source_type"] for f in _load(DATASET / "manifest.json")["files"]}
        specify = _load(SPECIFY_RUN)["runs"][0]
        self.specs = {sp["feature_id"]: sp for sp in specify["specs_before"]}  # as the writer left them
        self.spec_flags = {f["text"]: f for f in specify["citations"]["findings"] if not f["supported"]}  # what the real checker rejected

    # ---- structured calls (call_structured) ----

    def classify(self, *, model, system, user, output_model):
        name = re.search(r'<file name="([^"]*)"', user).group(1)
        # A file the dataset doesn't know: a CSV is a ticket export, anything else is read as an idea. The idea guess is
        # wrong for an interview on purpose, so a test can correct it.
        kind = self.manifest.get(name, "ticket" if name.endswith(".csv") else "idea")
        return Classification(source_type=kind, reason=f"Replayed from the dataset manifest for {name}.")

    def synthesize(self, *, model, system, user, output_model):
        return ProblemList(problems=[Problem(**p) for p in self.problems])

    def define(self, *, model, system, user, output_model):
        problem_id = re.search(r'<problem id="(PR-\d+)">', user).group(1)
        f = self.features[problem_id.replace("PR-", "FT-")]
        return FeatureDraft(title=f["title"], user_stories=f["user_stories"], acceptance_criteria=f["acceptance_criteria"],
                            edge_cases=f["edge_cases"], out_of_scope=f["out_of_scope"])

    def prd(self, *, model, system, user, output_model):
        p = self.prd_first_draft if self.flag_prd else self.prd_draft
        # Open questions the writer wrote. The ones code adds (assumptions, choices) are rebuilt by assemble().
        writer_questions = [{"text": q["text"], "kind": q["kind"], "evidence_ids": q["evidence_ids"]}
                            for q in p["open_questions"] if q["origin"] in ("writer", "removed")]
        keep = ["summary", "problem_statement", "target_users", "goals", "non_goals", "success_metrics", "dependencies", "risks"]
        return PrdDraft(**{k: p[k] for k in keep}, open_questions=writer_questions)

    def spec_writer(self, *, model, system, user, output_model):
        feature_id = re.search(r'<feature id="([^"]+)">', user).group(1)
        return draft_from_spec(self.specs[feature_id])

    def design_writer(self, *, model, system, user, output_model):
        spec = self.design
        if output_model is SurfaceSet:
            # A criterion the saved run didn't classify itself (its feature already had a surface) has no reason saved.
            asked = {c["id"] for c in _json_block(user, "criteria")}
            return SurfaceSet(items=[
                SurfaceItem(criterion=c["id"], surface=c["surface"], certain=c["surface_certain"] or not c["surface_reason"],
                            reason=c["surface_reason"] or "Replayed from the saved design run.")
                for c in spec["criteria"] if c["id"] in asked])
        if output_model is ScreenInventory:
            drop = {"id"}
            return ScreenInventory(
                screens=[ScreenDraft(**{k: v for k, v in s.items() if k not in drop}) for s in spec["screens"]],
                messages=[MessageDraft(**{k: v for k, v in m.items() if k not in drop}) for m in spec["messages"]],
                behind_the_scenes=[SystemCheck(**n) for n in spec["behind_the_scenes"]])
        if output_model is FlowSet:
            feature_id = _json_block(user, "feature")["id"]
            return FlowSet(flows=[f for f in spec["flows"] if f["story_id"].startswith(feature_id + ".")])
        raise AssertionError(f"The design replay was asked for {output_model.__name__}, which it doesn't know")

    # ---- agents (call_with_tools): ask to read, then submit ----

    def problem_critic(self, model, system, messages, tools, effort="medium", max_tokens=8000):
        brief = _first_message(messages)
        problem = _json_block(brief, "problem")
        number = int(re.search(r'<problem number="(\d+)">', brief).group(1))
        review = self.features[f"FT-{number}"]["problem_review"]
        ids = problem["evidence_ids"]
        if not _tool_results_seen(messages):
            reads = [_use(f"g{n}", "get_evidence", ids=ids[i:i + 40]) for n, i in enumerate(range(0, len(ids), 40))]
            return _turn(_use("s", "search_evidence", query=problem["title"], k=3), *reads)
        kept = [i for i in ids if i not in review["evidence_removed"]]
        return _turn(_use("v", "verdict", decision=review["decision"], reason=review["reason"], evidence_ids=kept))

    def feature_critic(self, model, system, messages, tools, effort="medium", max_tokens=8000):
        feature = _json_block(_first_message(messages), "feature")
        recorded = next(f for f in self.features.values() if f["title"] == feature["title"])["review"]
        if not _tool_results_seen(messages):
            ids = list(dict.fromkeys(i for s in feature["stories"] for i in s["cites"]))
            return _turn(_use("g", "get_evidence", ids=ids))
        return _turn(_use("r", "submit_review", summary=recorded["summary"],
                          stories=[{"story": f["story"], "supported": f["supported"], "reason": f["reason"]} for f in recorded["story_findings"]],
                          criteria=[{"criterion": f["criterion"], "testable": f["testable"], "reason": f["reason"]} for f in recorded["criterion_findings"]]))

    def citation_checker(self, model, system, messages, tools, effort="medium", max_tokens=8000):
        sentences = _json_block(_first_message(messages), "sentences")
        if not _tool_results_seen(messages):
            ids = list(dict.fromkeys(i for s in sentences for i in s["cites"]))
            return _turn(_use("g", "get_evidence", ids=ids))
        def finding(s):
            if self.flag_prd and s["text"] == self.flag_text:
                return {"sentence": s["number"], "supported": False, "reason": self.flag_reason}
            if s["text"] in self.spec_flags:  # a spec line the real checker rejected: it arrives as a check, with the checker's reason
                return {"sentence": s["number"], "supported": False, "reason": self.spec_flags[s["text"]]["reason"]}
            return {"sentence": s["number"], "supported": True, "reason": "Every clause is in the cited items (replayed from the saved run)."}
        return _turn(_use("c", "submit_check", findings=[finding(s) for s in sentences]))

    def prd_fixer(self, *, model, system, user, output_model):
        # No answer for any flagged sentence. In flagged mode the loop is off and this is never called (see FlaggedModeSettings).
        return CorrectionSet(corrections=[])

    def prototype_builder(self, spec, scope, out_dir, *, project_id, design_version):
        """Stand in for the agent: copy the built files of a saved real build into the folder, and hand back that build's report."""
        from app.agents.prototype_builder import BuildReport

        shutil.rmtree(out_dir, ignore_errors=True)
        shutil.copytree(PROTOTYPE_BUILD / "built", out_dir / "dist")
        if (PROTOTYPE_BUILD / "vision.json").is_file():  # the vision check's saved flags for this build: advice shown beside the report
            shutil.copy(PROTOTYPE_BUILD / "vision.json", out_dir / "vision.json")
        saved = json.loads((PROTOTYPE_BUILD / "report.json").read_text(encoding="utf-8"))
        return BuildReport.model_validate({**saved, "project_id": project_id, "design_version": design_version})

    def design_critic(self, model, system, messages, tools, effort="medium", max_tokens=8000):
        feature = _json_block(_first_message(messages), "feature")
        if not _tool_results_seen(messages):
            return _turn(_use("g", "get_screen", ids=[s["id"] for s in self.design["screens"]]))
        findings = []
        for c in feature["criteria"]:
            f = self.design_findings[c["id"]]
            findings.append({"criterion": c["id"], "satisfiable": f["satisfiable"], "via_story": f["via_story"],
                             "via_message": f["via_message"], "reason": f["reason"]})
        return _turn(_use("r", "submit_review", summary="Replayed from the saved design run.", criteria=findings))


class FlaggedModeSettings:
    """The real settings, except that the PRD fix loop is off while flagged mode is on (like SPECWRIGHT_PRD_FIX_ROUNDS=0)."""

    def __init__(self, real, replay: Replay) -> None:
        self._real, self._replay = real, replay

    def __getattr__(self, name: str):
        if name == "prd_fix_rounds" and self._replay.flag_prd:
            return 0
        return getattr(self._real, name)


def install(setattr: Callable) -> Replay:
    """Put the replay in place of every model call. `setattr` is monkeypatch.setattr (tests) or the builtin (the launcher)."""
    from app import prototypes
    from app.agents import citation_checker, critic, design_critic, feature_critic
    from app.stages import classify, define, design, prd, prd_fix, specify, synthesize

    r = Replay()
    setattr(classify, "call_structured", r.classify)
    setattr(synthesize, "call_structured", r.synthesize)
    setattr(define, "call_structured", r.define)
    setattr(prd, "call_structured", r.prd)
    setattr(prd_fix, "call_structured", r.prd_fixer)
    setattr(specify, "call_structured", r.spec_writer)
    setattr(prd_fix, "settings", FlaggedModeSettings(prd_fix.settings, r))
    setattr(design, "call_structured", r.design_writer)
    setattr(critic, "call_with_tools", r.problem_critic)
    setattr(feature_critic, "call_with_tools", r.feature_critic)
    setattr(citation_checker, "call_with_tools", r.citation_checker)
    setattr(design_critic, "call_with_tools", r.design_critic)
    setattr(prototypes, "build_prototype", r.prototype_builder)
    return r

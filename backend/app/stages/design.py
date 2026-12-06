"""Stage 5: the design. Turn an accepted PRD into screens, components and one flow per user story.

    accepted PRD ──► screens (Sonnet, one call) ──► flows (Sonnet, one call per feature) ──► code checks
                                                                                      └──► design critic (Opus, agents/design_critic.py)

Why two kinds of call? A full spec for twenty stories is more JSON than one answer can hold (the
limit is 16,000 tokens, llm.py). The screens are shared by every feature, so they are written first,
once. Then each feature's flows are written against that fixed list of screens, in parallel.

Claude writes what needs design judgment: which screens exist, what is on them, and how a user
moves between them. Code does everything with one right answer (ADR 0004 again, ADR 0031 here):
- the IDs. A story is `FT-4.S2` (feature 4, story 2) and a criterion is `FT-4.AC3`. Stories and
  criteria had no IDs before, and a model can't be trusted to number the same thing the same way twice.
  Screens are `SC-1`, `SC-2`, ... in the order the model listed them, and SC-1 is the home screen.
- the story and criterion text. They are COPIED from the PRD's scope, never rewritten.
- the checks. Does every story have a screen and a flow, does every criterion land on a state or a
  step, do the steps point at real screens, are all components from the design system, can every
  screen be reached? None of them calls a model.

Then agents/design_critic.py (Opus) reads each feature's criteria against its flows and flags the
criteria a user couldn't actually satisfy. It reports and never edits (ADR 0024).

Two things a beginner may wonder about the criteria:
- An acceptance criterion belongs to a FEATURE here, not to one story (see AcceptanceCriterion in
  schemas.py). So "every criterion maps to a state or a step" is checked across the whole feature.
- A criterion is "covered" when some state or some step names its ID. Code can check that the ID is
  named. Whether the flow really lets a user satisfy it is judgment, and that is the critic's job.
"""

import json
import re
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path

from pydantic import BaseModel, Field

from app.config import settings
from app.design_system import COMPONENTS, STANDARD_STATES, describe
from app.llm import StructuredOutputError, call_structured
from app.stages.prd import CheckResult, Prd, ScopeItem

PROMPT_DIR = Path(__file__).parent.parent / "prompts"
ENTRY_SCREEN = "SC-1"  # the first screen the model lists is the home screen


def available_prompts(pattern: str = "design_v*.md") -> list[str]:
    return sorted(p.stem for p in PROMPT_DIR.glob(pattern))


def load_prompt(version: str | None = None, *, flows: bool = False) -> str:
    """`design_vN` writes the screens. `design_flows_vN` writes the flows."""
    version = version or (settings.design_flows_prompt if flows else settings.design_prompt)
    known = available_prompts("design_flows_v*.md" if flows else "design_v*.md")
    if version not in known:  # only files we ship, so no "../../x"
        raise ValueError(f"Unknown prompt {version!r}. Choose from {known}")
    return (PROMPT_DIR / f"{version}.md").read_text(encoding="utf-8")


# ---- IDs for stories and criteria, made in code ----------------------------------

class StoryRef(BaseModel):
    id: str  # "FT-4.S2"
    feature_id: str
    number: int
    text: str


class CriterionRef(BaseModel):
    id: str  # "FT-4.AC3"
    feature_id: str
    number: int
    given: str
    when: str
    then: str

    @property
    def text(self) -> str:
        return f"Given {self.given}, when {self.when}, then {self.then}"


def story_refs(prd: Prd) -> list[StoryRef]:
    return [StoryRef(id=f"{item.feature_id}.S{n}", feature_id=item.feature_id, number=n, text=s.story)
            for item in prd.scope for n, s in enumerate(item.user_stories, start=1)]


def criterion_refs(prd: Prd) -> list[CriterionRef]:
    return [CriterionRef(id=f"{item.feature_id}.AC{n}", feature_id=item.feature_id, number=n,
                         given=c.given, when=c.when, then=c.then)
            for item in prd.scope for n, c in enumerate(item.acceptance_criteria, start=1)]


# ---- what Claude writes ------------------------------------------------------------

class ScreenState(BaseModel):
    name: str = Field(min_length=1, description="empty, loading, error, success, or a state a story needs, in lower case")
    description: str = Field(min_length=1, description="What the user sees in this state, one or two sentences")
    criteria: list[str] = Field(
        default_factory=list, description="IDs (like FT-4.AC3) of the acceptance criteria whose Then this state shows")


class Component(BaseModel):
    type: str = Field(description="One name from the design system")
    name: str = Field(min_length=1, description="What this one is, e.g. 'Profile list'")
    shows: list[str] = Field(description="The data it shows, one short phrase each")
    actions: list[str] = Field(description="The actions it offers the user, one short phrase each")


class ScreenDraft(BaseModel):
    """A screen as Claude writes it. Code adds the ID."""

    name: str = Field(min_length=1, description="Short screen name, e.g. 'Patient profiles'")
    purpose: str = Field(min_length=1, description="What the user comes here to do, one sentence")
    persona: str = Field(min_length=1, description="Who uses it, in the words of the stories ('patient', 'front desk staff')")
    story_ids: list[str] = Field(description="IDs (like FT-4.S2) of the stories this screen serves")
    states: list[ScreenState]
    components: list[Component]


class ScreenInventory(BaseModel):
    screens: list[ScreenDraft] = Field(min_length=1, description="The first screen is the home screen")


class FlowStep(BaseModel):
    screen: str = Field(description="ID of the screen the user is on, like SC-2")
    action: str = Field(min_length=1, description="What the user does here, one short phrase")
    next_screen: str = Field(description="ID of the screen they are on afterwards. The same ID if they stay")
    next_state: str | None = Field(
        default=None, description="The state of next_screen they see (error, success, ...). Leave empty for the normal one")
    criteria: list[str] = Field(
        default_factory=list, description="IDs (like FT-4.AC3) of the acceptance criteria this step lets the user satisfy")


class Branch(BaseModel):
    at_step: int = Field(ge=1, description="Number of the main step (starting at 1) whose screen this branch leaves from")
    condition: str = Field(min_length=1, description="When this happens instead: an error or an edge case from the criteria")
    steps: list[FlowStep] = Field(min_length=1, description="The first step starts on the same screen as the main step")


class Flow(BaseModel):
    story_id: str = Field(description="ID of the story, like FT-4.S2")
    steps: list[FlowStep] = Field(min_length=1, description="The normal path, in order")
    branches: list[Branch] = Field(default_factory=list, description="The error and edge cases from the criteria")


class FlowSet(BaseModel):
    flows: list[Flow]


# ---- what we hand back --------------------------------------------------------------

class Screen(ScreenDraft):
    id: str  # "SC-3"


class DesignSpec(BaseModel):
    """The design: the screens, and one flow per story. The stories and criteria are copied in for reading."""

    entry_screen: str = ENTRY_SCREEN
    stories: list[StoryRef]
    criteria: list[CriterionRef]
    screens: list[Screen]
    flows: list[Flow]
    # A flows call that never returned a valid answer. The code check "stories_have_flows" then fails too.
    errors: list[str] = Field(default_factory=list)
    prompt: str = ""
    flows_prompt: str = ""
    model: str = ""

    def screen(self, screen_id: str) -> Screen | None:
        return next((s for s in self.screens if s.id == screen_id), None)

    def flow_for(self, story_id: str) -> Flow | None:
        return next((f for f in self.flows if f.story_id == story_id), None)


def all_steps(flow: Flow) -> list[FlowStep]:
    """Every step of a flow, the normal path first and then each branch."""
    return list(flow.steps) + [s for b in flow.branches for s in b.steps]


# ---- the briefs Claude starts from ---------------------------------------------------

def _json(data: object) -> str:
    # Escaped, because the text came from uploaded files, through the PRD (see CLAUDE.md: uploads are untrusted).
    return escape(json.dumps(data, indent=1, ensure_ascii=False), quote=False)


def _scope_for_brief(item: ScopeItem) -> dict:
    return {
        "id": item.feature_id, "title": item.title,
        "stories": [{"id": f"{item.feature_id}.S{n}", "story": s.story} for n, s in enumerate(item.user_stories, start=1)],
        "criteria": [{"id": f"{item.feature_id}.AC{n}", "given": c.given, "when": c.when, "then": c.then}
                     for n, c in enumerate(item.acceptance_criteria, start=1)],
    }


def build_screens_brief(prd: Prd) -> str:
    personas = [{"name": p.name, "description": p.description.text} for p in prd.target_users]
    non_goals = [s.text for s in prd.non_goals]
    return (f"<design_system>\n{describe()}\n</design_system>\n\n"
            f"<standard_states>{', '.join(STANDARD_STATES)}</standard_states>\n\n"
            f"<personas>\n{_json(personas)}\n</personas>\n\n"
            f"<non_goals>\n{_json(non_goals)}\n</non_goals>\n\n"
            f"<features>\n{_json([_scope_for_brief(i) for i in prd.scope])}\n</features>")


def _screen_for_brief(s: Screen) -> dict:
    return {"id": s.id, "name": s.name, "purpose": s.purpose, "persona": s.persona, "story_ids": s.story_ids,
            "states": [{"name": st.name, "description": st.description, "criteria": st.criteria} for st in s.states],
            "components": [{"type": c.type, "name": c.name, "shows": c.shows, "actions": c.actions} for c in s.components]}


def build_flows_brief(item: ScopeItem, screens: list[Screen]) -> str:
    feature = _scope_for_brief(item)
    # Show which criteria a screen state already covers, so the writer spends its steps on the rest.
    on_state: dict[str, list[str]] = {}
    for s in screens:
        for st in s.states:
            for cid in st.criteria:
                on_state.setdefault(cid, []).append(f"{s.id}:{st.name}")
    for c in feature["criteria"]:
        c["already_on_state"] = on_state.get(c["id"], [])
    return (f"<screens>\n{_json([_screen_for_brief(s) for s in screens])}\n</screens>\n\n"
            f"<feature>\n{_json(feature)}\n</feature>")


# ---- writing -----------------------------------------------------------------------

def _write_flows(item: ScopeItem, screens: list[Screen], model: str, system: str) -> list[Flow]:
    return call_structured(model=model, system=system, user=build_flows_brief(item, screens), output_model=FlowSet).flows


def write_design(
    prd: Prd, *, prompt_version: str | None = None, flows_prompt_version: str | None = None,
    model: str | None = None, workers: int | None = None,
) -> DesignSpec:
    """Ask Sonnet for the screens, then for each feature's flows (in parallel), and add the IDs in code.

    Raises StructuredOutputError if the screens never come back valid: there is no design without them.
    A feature whose flows call fails does NOT raise. It is listed in `errors`, and its stories show up
    in the code check "stories_have_flows", so a PM sees exactly what is missing.
    """
    prompt_version = prompt_version or settings.design_prompt
    flows_prompt_version = flows_prompt_version or settings.design_flows_prompt
    model = model or settings.model_main
    inventory = call_structured(model=model, system=load_prompt(prompt_version),
                                user=build_screens_brief(prd), output_model=ScreenInventory)
    screens = [Screen(id=f"SC-{n}", **d.model_dump()) for n, d in enumerate(inventory.screens, start=1)]

    system = load_prompt(flows_prompt_version, flows=True)
    errors: list[str] = []

    def run(item: ScopeItem) -> list[Flow]:
        try:
            return _write_flows(item, screens, model, system)
        except StructuredOutputError as exc:
            errors.append(f"{item.feature_id}: {exc}")
            return []

    n_workers = max(1, workers or settings.critic_workers)
    if n_workers == 1 or len(prd.scope) <= 1:
        per_feature = [run(i) for i in prd.scope]
    else:
        with ThreadPoolExecutor(max_workers=n_workers) as pool:
            per_feature = list(pool.map(run, prd.scope))  # map keeps the input order
    return DesignSpec(
        stories=story_refs(prd), criteria=criterion_refs(prd), screens=screens,
        flows=[f for flows in per_feature for f in flows], errors=sorted(errors),
        prompt=prompt_version, flows_prompt=flows_prompt_version, model=model)


# ---- the code checks (no model) ------------------------------------------------------

def _result(name: str, problems: list[str]) -> CheckResult:
    return CheckResult(name=name, passed=not problems, problems=problems)


def check_stories_have_screens(spec: DesignSpec) -> CheckResult:
    """Every accepted story is served by at least one screen, and no screen serves a story that doesn't exist."""
    known = {s.id for s in spec.stories}
    served = {sid for sc in spec.screens for sid in sc.story_ids}
    problems = [f"{s.id} is served by no screen: {s.text}" for s in spec.stories if s.id not in served]
    problems += [f"{sc.id} serves {sid}, which is not an accepted story"
                 for sc in spec.screens for sid in sc.story_ids if sid not in known]
    return _result("stories_have_screens", problems)


def check_stories_have_flows(spec: DesignSpec) -> CheckResult:
    """Every accepted story has exactly one flow, and no flow is for a story that doesn't exist."""
    known = {s.id for s in spec.stories}
    counts: dict[str, int] = {}
    for f in spec.flows:
        counts[f.story_id] = counts.get(f.story_id, 0) + 1
    problems = [f"{s.id} has no flow: {s.text}" for s in spec.stories if counts.get(s.id, 0) == 0]
    problems += [f"{sid} has {n} flows, expected one" for sid, n in counts.items() if n > 1 and sid in known]
    problems += [f"A flow is for {sid}, which is not an accepted story" for sid in counts if sid not in known]
    problems += [f"The flows call failed for {e}" for e in spec.errors]
    return _result("stories_have_flows", problems)


def check_criteria_mapped(spec: DesignSpec) -> CheckResult:
    """Every acceptance criterion is named by at least one screen state or flow step, and no one names a made-up ID."""
    known = {c.id for c in spec.criteria}
    named: set[str] = set()
    problems: list[str] = []
    for sc in spec.screens:
        for st in sc.states:
            named.update(st.criteria)
            problems += [f"{sc.id} state {st.name!r} names {cid}, which is not an accepted criterion"
                         for cid in st.criteria if cid not in known]
    for f in spec.flows:
        for n, step in enumerate(f.steps, start=1):
            named.update(step.criteria)
            problems += [f"{f.story_id} step {n} names {cid}, which is not an accepted criterion"
                         for cid in step.criteria if cid not in known]
        for b, branch in enumerate(f.branches, start=1):
            for n, step in enumerate(branch.steps, start=1):
                named.update(step.criteria)
                problems += [f"{f.story_id} branch {b} step {n} names {cid}, which is not an accepted criterion"
                             for cid in step.criteria if cid not in known]
    problems = [f"{c.id} is on no state or step: {c.text}" for c in spec.criteria if c.id not in named] + problems
    return _result("criteria_mapped", problems)


def _check_steps(where: str, steps: list[FlowStep], spec: DesignSpec) -> list[str]:
    problems = []
    for n, step in enumerate(steps, start=1):
        for label, sid in (("screen", step.screen), ("next_screen", step.next_screen)):
            if spec.screen(sid) is None:
                problems.append(f"{where} step {n}: {label} {sid!r} is not a screen in the design")
        target = spec.screen(step.next_screen)
        if step.next_state and target and step.next_state.lower() not in {st.name.lower() for st in target.states}:
            problems.append(f"{where} step {n}: {target.id} has no state {step.next_state!r}")
        if n < len(steps) and step.next_screen != steps[n].screen:  # the next step must start where this one ended
            problems.append(f"{where} step {n} ends on {step.next_screen} but step {n + 1} starts on {steps[n].screen}")
    return problems


def check_flow_steps(spec: DesignSpec) -> CheckResult:
    """Every step points at a screen that exists, a named state exists on its screen, and each step starts where the last ended."""
    problems: list[str] = []
    for f in spec.flows:
        problems += _check_steps(f.story_id, f.steps, spec)
        for b, branch in enumerate(f.branches, start=1):
            where = f"{f.story_id} branch {b}"
            if branch.at_step > len(f.steps):
                problems.append(f"{where}: leaves from step {branch.at_step}, but the flow has {len(f.steps)} steps")
            elif branch.steps[0].screen != f.steps[branch.at_step - 1].screen:
                problems.append(f"{where}: starts on {branch.steps[0].screen}, but step {branch.at_step} is on {f.steps[branch.at_step - 1].screen}")
            problems += _check_steps(where, branch.steps, spec)
    return _result("flow_steps_valid", problems)


def check_components(spec: DesignSpec) -> CheckResult:
    """Every component is one of the design system's, and every screen has at least one."""
    problems = []
    for sc in spec.screens:
        if not sc.components:
            problems.append(f"{sc.id} has no components")
        problems += [f"{sc.id} uses {c.type!r} ({c.name}), which is not in the design system" for c in sc.components
                     if c.type not in COMPONENTS]
    return _result("components_in_design_system", problems)


def check_states(spec: DesignSpec) -> CheckResult:
    """Every screen has the four standard states, and no two states of a screen share a name."""
    problems = []
    for sc in spec.screens:
        names = [st.name.strip().lower() for st in sc.states]
        problems += [f"{sc.id} has no {name!r} state" for name in STANDARD_STATES if name not in names]
        problems += [f"{sc.id} has two states named {n!r}" for n in sorted({n for n in names if names.count(n) > 1})]
    return _result("standard_states", problems)


def reachable_screens(spec: DesignSpec) -> set[str]:
    """The screens a user can get to from the home screen by following steps of any flow (branches too)."""
    edges: dict[str, set[str]] = {}
    for f in spec.flows:
        for step in all_steps(f):
            edges.setdefault(step.screen, set()).add(step.next_screen)
    seen = {spec.entry_screen}
    queue = deque([spec.entry_screen])
    while queue:
        for nxt in edges.get(queue.popleft(), ()):
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return seen


def check_reachable(spec: DesignSpec) -> CheckResult:
    """The home screen exists and every screen can be reached from it."""
    if spec.screen(spec.entry_screen) is None:
        return _result("screens_reachable", [f"There is no home screen {spec.entry_screen}"])
    reached = reachable_screens(spec)
    return _result("screens_reachable", [f"{sc.id} ({sc.name}) can't be reached from {spec.entry_screen} by any flow"
                                         for sc in spec.screens if sc.id not in reached])


def run_code_checks(spec: DesignSpec) -> list[CheckResult]:
    """All seven code checks. No model, no network, same answer every time."""
    return [check_stories_have_screens(spec), check_stories_have_flows(spec), check_criteria_mapped(spec),
            check_flow_steps(spec), check_components(spec), check_states(spec), check_reachable(spec)]


def criteria_named(spec: DesignSpec) -> set[str]:
    """The IDs of the criteria that some state or step names (a real criterion only). The eval's 'criteria covered'."""
    known = {c.id for c in spec.criteria}
    named = {cid for sc in spec.screens for st in sc.states for cid in st.criteria}
    named |= {cid for f in spec.flows for step in all_steps(f) for cid in step.criteria}
    return named & known


# ---- the Markdown file ----------------------------------------------------------------

def _label(text: str, limit: int = 70) -> str:
    """Make text safe inside a Mermaid quoted label: no quotes, pipes, markup characters or line breaks."""
    clean = " ".join(text.split())
    for bad, good in (('"', "'"), ("|", "/"), ("`", "'"), ("<", "("), (">", ")"), ("#", "no. "), (";", ","),
                      ("[", "("), ("]", ")"), ("{", "("), ("}", ")")):
        clean = clean.replace(bad, good)
    return clean if len(clean) <= limit else clean[: limit - 3].rstrip() + "..."


def _node(screen_id: str) -> str:
    return re.sub(r"\W", "", screen_id) or "X"  # SC-1 -> SC1: a hyphen would be read as part of an arrow


def mermaid_for(flow: Flow, spec: DesignSpec) -> str:
    """One flow as a Mermaid flowchart. The normal path has solid arrows, the branches dashed ones."""
    used = list(dict.fromkeys(i for s in all_steps(flow) for i in (s.screen, s.next_screen)))
    lines = ["flowchart TD"]
    for sid in used:
        screen = spec.screen(sid)
        lines.append(f'    {_node(sid)}["{_label(screen.name if screen else sid)}"]')

    def edge(step: FlowStep, prefix: str, arrow: str) -> str:
        said = _label(prefix + step.action) + (f" ({_label(step.next_state, 20)} state)" if step.next_state else "")
        return f'    {_node(step.screen)} {arrow}|"{said}"| {_node(step.next_screen)}'

    for step in flow.steps:
        lines.append(edge(step, "", "-->"))
    for branch in flow.branches:
        for n, step in enumerate(branch.steps):
            lines.append(edge(step, f"If {branch.condition}: " if n == 0 else "", "-.->"))
    return "\n".join(lines)


def render_markdown(spec: DesignSpec, title: str = "Design spec") -> str:
    """The design as Markdown: the screens, then each story's flow as a Mermaid diagram and a plain list."""
    stories = {s.id: s for s in spec.stories}
    criteria = spec.criteria
    criteria_shown: set[str] = set()
    out = [f"# {title}", "", "## Screens", ""]
    for sc in spec.screens:
        out += [f"### {sc.id}: {sc.name}" + (" (home)" if sc.id == spec.entry_screen else ""), "",
                f"**Purpose.** {sc.purpose}", "", f"**Used by.** {sc.persona}", ""]
        if sc.story_ids:
            out += ["**Serves**", ""] + [f"- {sid}: {stories[sid].text}" if sid in stories else f"- {sid}" for sid in sc.story_ids] + [""]
        out += ["**States**", ""]
        for st in sc.states:
            met = f" *(criteria: {', '.join(st.criteria)})*" if st.criteria else ""
            out.append(f"- **{st.name}.** {st.description}{met}")
        out += ["", "**Components**", "", "| Component | Name | Shows | Actions |", "| --- | --- | --- | --- |"]
        for c in sc.components:
            out.append(f"| {c.type} | {_cell(c.name)} | {_cell('; '.join(c.shows))} | {_cell('; '.join(c.actions))} |")
        out.append("")
    out += ["## Flows", ""]
    for s in spec.stories:
        out += [f"### {s.id}: {s.text}", ""]
        flow = spec.flow_for(s.id)
        if flow is None:
            out += ["No flow was written for this story.", ""]
            continue
        out += ["```mermaid", mermaid_for(flow, spec), "```", ""]
        for n, step in enumerate(flow.steps, start=1):
            out.append(f"{n}. On {_name(step.screen, spec)}: {step.action}. Next: {_name(step.next_screen, spec)}"
                       + (f", {step.next_state} state" if step.next_state else "") + _met(step))
        for branch in flow.branches:
            out += ["", f"*If {branch.condition} (from step {branch.at_step}):*", ""]
            for n, step in enumerate(branch.steps, start=1):
                out.append(f"{n}. On {_name(step.screen, spec)}: {step.action}. Next: {_name(step.next_screen, spec)}"
                           + (f", {step.next_state} state" if step.next_state else "") + _met(step))
        if s.feature_id not in criteria_shown:  # a feature's criteria are listed once, under its first story
            criteria_shown.add(s.feature_id)
            out += ["", f"*Criteria of {s.feature_id}, which its flows must let a user satisfy:*", ""]
            out += [f"- {c.id}: {c.text}" for c in criteria if c.feature_id == s.feature_id]
        out.append("")
    return "\n".join(out)


def _name(screen_id: str, spec: DesignSpec) -> str:
    screen = spec.screen(screen_id)
    return f"{screen.name} ({screen_id})" if screen else screen_id


def _met(step: FlowStep) -> str:
    return f" *(criteria: {', '.join(step.criteria)})*" if step.criteria else ""


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")

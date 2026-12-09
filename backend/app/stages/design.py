"""Stage 5: the design. Turn an accepted PRD into screens, message templates and one flow per user story.

    accepted PRD ──► classify surfaces ──► screens + messages + behind-the-scenes (Sonnet, one call) ──► flows (Sonnet, one call per feature)
                       (only criteria that                                                                      │
                        have none yet)                      design critic (Opus) ◄── fix loop (up to 2 rounds) ◄── code checks

Why two kinds of writing call? A full spec for twenty stories is more JSON than one answer can hold (the
limit is 16,000 tokens, llm.py). The screens are shared by every feature, so they are written first,
once. Then each feature's flows are written against that fixed list of screens, in parallel.

Every acceptance criterion has a SURFACE (ADR 0032): where its Then happens. The design builds a
different thing for each:
- screen:  a user sees or does it on a screen            -> a screen state or a flow step
- message: the product sends a person an SMS/push/email  -> a message template (channel, trigger, timing, text)
- system:  it happens inside the product, nobody sees it -> "Behind the scenes", with how a tester would check it
`define` sets the surface for new features. A feature saved before that has none, so this stage asks the
model to classify those criteria first, and says how sure it was. The uncertain ones are what a PM reads.

Claude writes what needs design judgment: which screens exist, what is on them, what each message says,
how a user moves between screens. Code does everything with one right answer (ADR 0004 again, ADR 0031 here):
- the IDs. A story is `FT-4.S2` (feature 4, story 2) and a criterion is `FT-4.AC3`. Stories and
  criteria had no IDs before, and a model can't be trusted to number the same thing the same way twice.
  Screens are `SC-1`, `SC-2`, ... in the order the model listed them (SC-1 is the home screen) and messages are `MSG-1`, ...
- the story and criterion text. They are COPIED from the PRD's scope, never rewritten.
- the checks. Does every story have a screen and a flow, does every criterion land where its surface says,
  do the steps point at real screens, are all components from the design system, can every screen be reached? None calls a model.

A failed check goes back to the writer (stages/design_fix.py, up to two rounds). Then
agents/design_critic.py (Opus) reads each feature's screen and message criteria against its flows and
templates, and flags the ones a user couldn't actually satisfy. It reports and never edits (ADR 0024).

Two things a beginner may wonder about the criteria:
- An acceptance criterion belongs to a FEATURE here, not to one story (see AcceptanceCriterion in
  schemas.py). So "every criterion is covered" is checked across the whole feature.
- A criterion is "covered" when the place its surface points at names its ID. Code can check that the ID is
  named. Whether the design really lets a user satisfy it is judgment, and that is the critic's job.
"""

import json
import re
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.config import settings
from app.design_system import CHANNELS, COMPONENTS, STANDARD_STATES, describe, describe_channels
from app.llm import StructuredOutputError, call_structured
from app.schemas import Surface
from app.stages.prd import CheckResult, Prd, ScopeItem

PROMPT_DIR = Path(__file__).parent.parent / "prompts"
ENTRY_SCREEN = "SC-1"  # the first screen the model lists is the home screen

PROMPT_PATTERNS = {"screens": "design_v*.md", "flows": "design_flows_v*.md", "surface": "design_surface_v*.md"}


def available_prompts(pattern: str = "design_v*.md") -> list[str]:
    return sorted(p.stem for p in PROMPT_DIR.glob(pattern))


def load_prompt(version: str | None = None, *, kind: str = "screens") -> str:
    """`screens` is design_vN, `flows` is design_flows_vN, `surface` is design_surface_vN."""
    defaults = {"screens": settings.design_prompt, "flows": settings.design_flows_prompt, "surface": settings.design_surface_prompt}
    version = version or defaults[kind]
    known = available_prompts(PROMPT_PATTERNS[kind])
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
    # Where the Then happens (ADR 0032). `surface_source` says who decided: the feature itself (define or the PM),
    # the design stage's classifier, or nobody yet ("assumed": the classifier never answered for it, so screen is a guess).
    surface: Surface = "screen"
    surface_source: Literal["feature", "design", "assumed"] = "assumed"
    surface_certain: bool = False  # false when the classifier was torn, or never answered
    surface_reason: str = ""

    @property
    def text(self) -> str:
        return f"Given {self.given}, when {self.when}, then {self.then}"


def story_refs(prd: Prd) -> list[StoryRef]:
    return [StoryRef(id=f"{item.feature_id}.S{n}", feature_id=item.feature_id, number=n, text=s.story)
            for item in prd.scope for n, s in enumerate(item.user_stories, start=1)]


def criterion_refs(prd: Prd) -> list[CriterionRef]:
    """Every criterion with its ID. A criterion whose feature set a surface keeps it (certain). The rest are `assumed` until classified."""
    refs = []
    for item in prd.scope:
        for n, c in enumerate(item.acceptance_criteria, start=1):
            extra = dict(surface=c.surface, surface_source="feature", surface_certain=True) if c.surface else {}
            refs.append(CriterionRef(id=f"{item.feature_id}.AC{n}", feature_id=item.feature_id, number=n,
                                     given=c.given, when=c.when, then=c.then, **extra))
    return refs


# ---- what Claude writes ------------------------------------------------------------

class SurfaceItem(BaseModel):
    criterion: str = Field(description="The criterion's ID, like FT-4.AC3")
    surface: Surface
    certain: bool = Field(description="False when two surfaces fit and you are guessing, or the Then is vague about who sees it")
    reason: str = Field(min_length=1, description="One line, under 25 words: what the observer looks at to pass or fail it")


class SurfaceSet(BaseModel):
    items: list[SurfaceItem]


class ScreenState(BaseModel):
    name: str = Field(min_length=1, description="empty, loading, error, success, or a state a story needs, in lower case")
    description: str = Field(min_length=1, description="What the user sees in this state, one or two sentences")
    criteria: list[str] = Field(
        default_factory=list, description="IDs (like FT-4.AC3) of the screen criteria whose Then this state shows")


class Component(BaseModel):
    type: str = Field(description="One name from the design system")
    name: str = Field(min_length=1, description="What this one is, e.g. 'Profile list'")
    shows: list[str] = Field(description="The data it shows, one short phrase each")
    actions: list[str] = Field(description="The actions it offers the user, one short phrase each")
    # Session 29, ADR 0043. A banner that says "could not save" has no business on screen while nothing has gone wrong. Empty means "in every
    # state", which is what every design before design_v4 meant.
    # Required in the schema Claude sees, but a design saved before Session 29 still loads (the validator below fills in []). Why: strict tool
    # use gives every optional field a share of a grammar size limit, and with `shown_in` optional the fix loop's schema (DesignFixes) was refused as "too large".
    shown_in: list[str] = Field(
        description="The states this component is on screen in, by name (like ['error']). [] when it is there in every state")

    @model_validator(mode="before")
    @classmethod
    def _saved_before_shown_in_existed(cls, data):
        if isinstance(data, dict) and "shown_in" not in data:
            return {**data, "shown_in": []}
        return data


class ScreenDraft(BaseModel):
    """A screen as Claude writes it. Code adds the ID."""

    name: str = Field(min_length=1, description="Short screen name, e.g. 'Saved addresses'")
    purpose: str = Field(min_length=1, description="What the user comes here to do, one sentence")
    persona: str = Field(min_length=1, description="Who uses it, in the words of the stories ('shopper', 'finance admin')")
    story_ids: list[str] = Field(description="IDs (like FT-4.S2) of the stories this screen serves")
    states: list[ScreenState]
    components: list[Component]


class MessageDraft(BaseModel):
    """A message template as Claude writes it. Code adds the ID."""

    name: str = Field(min_length=1, description="What it is, e.g. 'Order shipped'")
    channel: str = Field(description="One name from the channels list: sms, push or email")
    recipient: str = Field(min_length=1, description="Who gets it, e.g. 'the approver'")
    trigger: str = Field(min_length=1, description="The event that sends it, e.g. 'a duplicate charge is refunded'")
    timing: str = Field(min_length=1, description="When it is sent after the trigger, with the number from the criterion")
    text: str = Field(min_length=1, description="The words, as a template with {placeholders} for the data it fills in")
    criteria: list[str] = Field(description="IDs (like FT-8.AC6) of the message criteria this template satisfies")


class SystemCheck(BaseModel):
    """One entry under "Behind the scenes": how a tester would pass or fail a system criterion."""

    criterion: str = Field(description="The criterion's ID, like FT-4.AC1")
    how_tested: str = Field(min_length=1, description="What is measured, from what, and what counts as a pass. One or two sentences")


class ScreenInventory(BaseModel):
    screens: list[ScreenDraft] = Field(min_length=1, description="The first screen is the home screen")
    messages: list[MessageDraft] = Field(default_factory=list, description="One per message the message criteria ask for")
    behind_the_scenes: list[SystemCheck] = Field(default_factory=list, description="One per system criterion")


class FlowStep(BaseModel):
    screen: str = Field(description="ID of the screen the user is on, like SC-2")
    action: str = Field(min_length=1, description="What the user does here, one short phrase")
    next_screen: str = Field(description="ID of the screen they are on afterwards. The same ID if they stay")
    next_state: str | None = Field(
        default=None, description="The state of next_screen they see (error, success, ...). Leave empty for the normal one")
    criteria: list[str] = Field(
        default_factory=list, description="IDs (like FT-4.AC3) of the screen criteria this step lets the user satisfy")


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


class Message(MessageDraft):
    id: str  # "MSG-2"


class DesignFixRound(BaseModel):
    """One pass of the fix loop (stages/design_fix.py): what failed, what the writer changed, and whether it helped."""

    round: int
    failed_checks: list[str]
    problems: list[str]  # every problem line the writer was sent (failed checks, then critic flags), so a PM can read what it was asked to fix
    problems_before: int  # check problems plus critic flags and unreviewed criteria
    problems_after: int  # the same count on the writer's version, whether or not it was kept
    flagged: list[str] = Field(default_factory=list)  # criteria the design critic flagged and the writer was sent
    critic_before: int = 0  # critic flags and unreviewed criteria before the round (0 when no critic ran)
    critic_after: int = 0
    outcome: Literal["kept", "reverted", "writer_error"]
    changed: dict[str, int] = Field(default_factory=dict)  # items replaced or added, by kind
    ignored: list[str] = Field(default_factory=list)  # items with an ID code won't accept
    error: str | None = None


class DesignWriteRetry(BaseModel):
    """The first write was too thin to keep, so it was thrown away and the design was written once more (Session 25, ADR 0037).

    Recorded with the saved design so a PM can see that it happened and why. The counts are over screen and message
    criteria only: a system criterion has no screen to show.
    """

    reason: str  # in words, e.g. "1 screen for 5 accepted features"
    first_screens: int
    first_messages: int
    first_covered: int  # screen and message criteria the first write covered
    first_total: int  # screen and message criteria in the PRD
    outcome: Literal["rewritten", "kept_first"]  # "kept_first": the second write failed, so the first one stands
    second_screens: int | None = None
    second_covered: int | None = None
    error: str | None = None


class DesignSpec(BaseModel):
    """The design: screens, messages, behind-the-scenes notes and one flow per story. Stories and criteria are copied in for reading."""

    entry_screen: str = ENTRY_SCREEN
    stories: list[StoryRef]
    criteria: list[CriterionRef]
    screens: list[Screen]
    messages: list[Message] = Field(default_factory=list)
    behind_the_scenes: list[SystemCheck] = Field(default_factory=list)
    flows: list[Flow]
    # A model call that never returned a valid answer: "FT-1: ..." for a feature's flows, "surfaces: ..." for the classifier.
    errors: list[str] = Field(default_factory=list)
    fix_rounds: list[DesignFixRound] = Field(default_factory=list)
    write_retry: DesignWriteRetry | None = None  # set when the first write was discarded and written again
    prompt: str = ""
    flows_prompt: str = ""
    model: str = ""

    def screen(self, screen_id: str) -> Screen | None:
        return next((s for s in self.screens if s.id == screen_id), None)

    def message(self, message_id: str) -> Message | None:
        return next((m for m in self.messages if m.id == message_id), None)

    def flow_for(self, story_id: str) -> Flow | None:
        return next((f for f in self.flows if f.story_id == story_id), None)

    @property
    def uncertain_surfaces(self) -> list[CriterionRef]:
        """Criteria whose surface the classifier wasn't sure of (or never decided). A PM reads these."""
        return [c for c in self.criteria if not c.surface_certain]


def all_steps(flow: Flow) -> list[FlowStep]:
    """Every step of a flow, the normal path first and then each branch."""
    return list(flow.steps) + [s for b in flow.branches for s in b.steps]


# ---- the briefs Claude starts from ---------------------------------------------------

def _json(data: object) -> str:
    # Escaped, because the text came from uploaded files, through the PRD (see CLAUDE.md: uploads are untrusted).
    return escape(json.dumps(data, indent=1, ensure_ascii=False), quote=False)


def _scope_for_brief(item: ScopeItem, criteria: list[CriterionRef]) -> dict:
    return {
        "id": item.feature_id, "title": item.title,
        "stories": [{"id": f"{item.feature_id}.S{n}", "story": s.story} for n, s in enumerate(item.user_stories, start=1)],
        "criteria": [{"id": c.id, "surface": c.surface, "given": c.given, "when": c.when, "then": c.then}
                     for c in criteria if c.feature_id == item.feature_id],
    }


def build_surface_brief(pending: list[CriterionRef]) -> str:
    shown = [{"id": c.id, "given": c.given, "when": c.when, "then": c.then} for c in pending]
    return f"<criteria>\n{_json(shown)}\n</criteria>"


def build_screens_brief(prd: Prd, criteria: list[CriterionRef]) -> str:
    personas = [{"name": p.name, "description": p.description.text} for p in prd.target_users]
    non_goals = [s.text for s in prd.non_goals]
    return (f"<design_system>\n{describe()}\n</design_system>\n\n"
            f"<channels>\n{describe_channels()}\n</channels>\n\n"
            f"<standard_states>{', '.join(STANDARD_STATES)}</standard_states>\n\n"
            f"<personas>\n{_json(personas)}\n</personas>\n\n"
            f"<non_goals>\n{_json(non_goals)}\n</non_goals>\n\n"
            f"<features>\n{_json([_scope_for_brief(i, criteria) for i in prd.scope])}\n</features>")


def _screen_for_brief(s: Screen) -> dict:
    return {"id": s.id, "name": s.name, "purpose": s.purpose, "persona": s.persona, "story_ids": s.story_ids,
            "states": [{"name": st.name, "description": st.description, "criteria": st.criteria} for st in s.states],
            "components": [{"type": c.type, "name": c.name, "shows": c.shows, "actions": c.actions, "shown_in": c.shown_in} for c in s.components]}


def build_flows_brief(item: ScopeItem, screens: list[Screen], criteria: list[CriterionRef]) -> str:
    feature = _scope_for_brief(item, criteria)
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

def classify_surfaces(criteria: list[CriterionRef], model: str, system: str) -> tuple[list[CriterionRef], str | None]:
    """Ask for the surface of every criterion that has none. Returns (the criteria, an error line or None).

    A criterion the model skips, or an ID it invents, changes nothing: the skipped one stays `assumed`
    (screen, uncertain), so a PM sees it. A feature that already set a surface is never asked about.
    """
    pending = [c for c in criteria if c.surface_source == "assumed"]
    if not pending:
        return criteria, None
    try:
        answer = call_structured(model=model, system=system, user=build_surface_brief(pending), output_model=SurfaceSet)
    except StructuredOutputError as exc:
        return criteria, f"surfaces: {exc}"
    by_id = {i.criterion: i for i in answer.items}  # if an ID is given twice, the last answer stands
    out = []
    for c in criteria:
        item = by_id.get(c.id) if c.surface_source == "assumed" else None
        if item is None:
            out.append(c)
        else:
            out.append(c.model_copy(update=dict(surface=item.surface, surface_source="design",
                                                surface_certain=item.certain, surface_reason=item.reason)))
    return out, None


def _write_flows(item: ScopeItem, screens: list[Screen], criteria: list[CriterionRef], model: str, system: str) -> list[Flow]:
    return call_structured(model=model, system=system, user=build_flows_brief(item, screens, criteria), output_model=FlowSet).flows


def _write_once(
    prd: Prd, *, prompt_version: str | None = None, flows_prompt_version: str | None = None,
    surface_prompt_version: str | None = None, model: str | None = None, workers: int | None = None,
) -> DesignSpec:
    """One write: classify surfaces if needed, ask Sonnet for the screens, messages and notes, then each feature's flows (in parallel).

    Raises StructuredOutputError if the screens never come back valid: there is no design without them.
    A feature whose flows call fails does NOT raise. It is listed in `errors`, and its stories show up
    in the code check "stories_have_flows", so a PM sees exactly what is missing (and the fix loop can write them).
    """
    prompt_version = prompt_version or settings.design_prompt
    flows_prompt_version = flows_prompt_version or settings.design_flows_prompt
    model = model or settings.model_main
    errors: list[str] = []

    criteria, surface_error = classify_surfaces(criterion_refs(prd), model, load_prompt(surface_prompt_version, kind="surface"))
    if surface_error:
        errors.append(surface_error)

    inventory = call_structured(model=model, system=load_prompt(prompt_version),
                                user=build_screens_brief(prd, criteria), output_model=ScreenInventory)
    screens = [Screen(id=f"SC-{n}", **d.model_dump()) for n, d in enumerate(inventory.screens, start=1)]
    messages = [Message(id=f"MSG-{n}", **d.model_dump()) for n, d in enumerate(inventory.messages, start=1)]

    system = load_prompt(flows_prompt_version, kind="flows")

    def run(item: ScopeItem) -> list[Flow]:
        try:
            return _write_flows(item, screens, criteria, model, system)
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
        stories=story_refs(prd), criteria=criteria, screens=screens, messages=messages,
        behind_the_scenes=inventory.behind_the_scenes, flows=[f for flows in per_feature for f in flows],
        errors=sorted(errors), prompt=prompt_version, flows_prompt=flows_prompt_version, model=model)


MIN_COVERED_SHARE = 0.5  # a first write that covers less than this share of screen and message criteria is thrown away


def _coverage(spec: DesignSpec) -> tuple[int, int]:
    """(screen and message criteria the design covers, screen and message criteria there are)."""
    wanted = {c.id for c in spec.criteria if c.surface in ("screen", "message")}
    return len(covered_criteria(spec) & wanted), len(wanted)


def weak_write_reason(spec: DesignSpec, accepted_features: int) -> str:
    """Why a first write is too thin to keep, or "" if it is fine. Plain code, no model.

    Two signs of a writer that gave up halfway (a real run once returned one screen with no components for
    five features): under half of the screen and message criteria covered, or fewer screens than accepted
    features. Every accepted feature needs somewhere to live, so one screen per feature is the least a design can have.
    A design with no screen or message criteria has nothing to cover, so only the screen count can fail it.
    """
    covered, total = _coverage(spec)
    reasons = []
    if total and covered / total < MIN_COVERED_SHARE:
        reasons.append(f"it covers {covered} of {total} screen and message criteria, under half")
    if len(spec.screens) < accepted_features:
        reasons.append(f"it has {len(spec.screens)} screen{'s' if len(spec.screens) != 1 else ''} for {accepted_features} accepted features")
    return "; ".join(reasons)


def write_design(
    prd: Prd, *, prompt_version: str | None = None, flows_prompt_version: str | None = None,
    surface_prompt_version: str | None = None, model: str | None = None, workers: int | None = None,
) -> DesignSpec:
    """Write the design. If the first write is too thin (see `weak_write_reason`), throw it away and write once more.

    At most one retry, and the second write is kept whatever it covers: the fix loop and the checks take it from there.
    The retry is recorded in `spec.write_retry`. If the second write raises, the first stands (a thin design beats none).
    Raises StructuredOutputError only if the first write's screens never come back valid.
    """
    options = dict(prompt_version=prompt_version, flows_prompt_version=flows_prompt_version,
                   surface_prompt_version=surface_prompt_version, model=model, workers=workers)
    first = _write_once(prd, **options)
    reason = weak_write_reason(first, len(prd.scope))
    if not reason:
        return first
    covered, total = _coverage(first)
    retry = DesignWriteRetry(reason=reason, first_screens=len(first.screens), first_messages=len(first.messages),
                             first_covered=covered, first_total=total, outcome="kept_first")
    try:
        second = _write_once(prd, **options)
    except StructuredOutputError as exc:
        retry.error = str(exc)
        first.write_retry = retry
        return first
    retry.outcome = "rewritten"
    retry.second_screens, retry.second_covered = len(second.screens), _coverage(second)[0]
    second.write_retry = retry
    return second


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
    # A failed flows call only matters while one of that feature's stories still has no flow (the fix loop may have written them).
    for e in spec.errors:
        feature_id = e.split(":")[0]
        if any(s.feature_id == feature_id and counts.get(s.id, 0) == 0 for s in spec.stories):
            problems.append(f"The flows call failed for {feature_id}")
    return _result("stories_have_flows", problems)


def _named_on_screens(spec: DesignSpec) -> tuple[set[str], list[str]]:
    """The criterion IDs that screen states and flow steps name, and a problem line for each ID that isn't a criterion."""
    known = {c.id for c in spec.criteria}
    named: set[str] = set()
    problems: list[str] = []

    def take(where: str, ids: list[str]) -> None:
        named.update(ids)
        problems.extend(f"{where} names {cid}, which is not an accepted criterion" for cid in ids if cid not in known)

    for sc in spec.screens:
        for st in sc.states:
            take(f"{sc.id} state {st.name!r}", st.criteria)
    for f in spec.flows:
        for n, step in enumerate(f.steps, start=1):
            take(f"{f.story_id} step {n}", step.criteria)
        for b, branch in enumerate(f.branches, start=1):
            for n, step in enumerate(branch.steps, start=1):
                take(f"{f.story_id} branch {b} step {n}", step.criteria)
    return named, problems


def covered_criteria(spec: DesignSpec) -> set[str]:
    """The criteria the design covers where their surface says: a state or step (screen), a template (message), a note (system)."""
    on_screens, _ = _named_on_screens(spec)
    in_messages = {cid for m in spec.messages for cid in m.criteria}
    noted = {n.criterion for n in spec.behind_the_scenes if n.how_tested.strip()}
    where = {"screen": on_screens, "message": in_messages, "system": noted}
    return {c.id for c in spec.criteria if c.id in where[c.surface]}


def check_criteria_mapped(spec: DesignSpec) -> CheckResult:
    """Every criterion is where its surface says (a state or step, a message template, a behind-the-scenes note)."""
    _, problems = _named_on_screens(spec)
    done = covered_criteria(spec)
    place = {"screen": "is on no state or step", "message": "is in no message template", "system": "has no behind-the-scenes note"}
    missing = [f"{c.id} ({c.surface}) {place[c.surface]}: {c.text}" for c in spec.criteria if c.id not in done]
    by_id = {c.id: c for c in spec.criteria}
    counts: dict[str, int] = {}
    for n in spec.behind_the_scenes:
        counts[n.criterion] = counts.get(n.criterion, 0) + 1
    notes = []
    for cid, n in counts.items():
        if cid not in by_id:
            notes.append(f"A behind-the-scenes note is for {cid}, which is not an accepted criterion")
        elif by_id[cid].surface != "system":
            notes.append(f"{cid} has a behind-the-scenes note, but it is a {by_id[cid].surface} criterion")
        elif n > 1:
            notes.append(f"{cid} has {n} behind-the-scenes notes, expected one")
    return _result("criteria_mapped", missing + problems + notes)


def check_messages(spec: DesignSpec) -> CheckResult:
    """Every message template has a channel from the list, a trigger, a timing and a text, and traces to a real criterion."""
    known = {c.id for c in spec.criteria}
    problems = []
    for m in spec.messages:
        if m.channel not in CHANNELS:
            problems.append(f"{m.id} ({m.name}) uses channel {m.channel!r}, which is not one of {', '.join(CHANNELS)}")
        for field in ("trigger", "timing", "text"):
            if not getattr(m, field).strip():
                problems.append(f"{m.id} ({m.name}) has no {field}")
        if not m.criteria:
            problems.append(f"{m.id} ({m.name}) satisfies no criterion")
        problems += [f"{m.id} names {cid}, which is not an accepted criterion" for cid in m.criteria if cid not in known]
    return _result("messages_valid", problems)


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
    """Every component is one of the design system's, every screen has at least one, and every `shown_in` names a state of its screen."""
    problems = []
    for sc in spec.screens:
        if not sc.components:
            problems.append(f"{sc.id} has no components")
        problems += [f"{sc.id} uses {c.type!r} ({c.name}), which is not in the design system" for c in sc.components
                     if c.type not in COMPONENTS]
        states = {st.name.strip().lower() for st in sc.states}
        # A typo here would hide a component in every state, so it is a failed check, and the fix loop sends it back to the writer.
        problems += [f"{sc.id} component {c.name!r} is shown_in {name!r}, which is not a state of the screen (its states: {', '.join(sorted(states))})"
                     for c in sc.components for name in c.shown_in if name.strip().lower() not in states]
        # A state with nothing on screen would be a blank page, so at least one component must be there in every state.
        problems += [f"{sc.id} has nothing on screen in the {st.name!r} state: every component is shown_in other states"
                     for st in sc.states if sc.components and not any(not c.shown_in or st.name.strip().lower() in {n.strip().lower() for n in c.shown_in}
                                                                       for c in sc.components)]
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
    """All eight code checks. No model, no network, same answer every time."""
    return [check_stories_have_screens(spec), check_stories_have_flows(spec), check_criteria_mapped(spec),
            check_messages(spec), check_flow_steps(spec), check_components(spec), check_states(spec), check_reachable(spec)]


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
    """The design as Markdown: screens, message templates, behind the scenes, then each story's flow as a Mermaid diagram and a plain list."""
    stories = {s.id: s for s in spec.stories}
    out = [f"# {title}", ""]
    if spec.write_retry:
        r = spec.write_retry
        out += [f"_The first write was discarded and written again: {r.reason}. "
                f"{'This is the second write.' if r.outcome == 'rewritten' else 'The second write failed, so this is the first.'}_", ""]
    out += ["## Screens", ""]
    for sc in spec.screens:
        out += [f"### {sc.id}: {sc.name}" + (" (home)" if sc.id == spec.entry_screen else ""), "",
                f"**Purpose.** {sc.purpose}", "", f"**Used by.** {sc.persona}", ""]
        if sc.story_ids:
            out += ["**Serves**", ""] + [f"- {sid}: {stories[sid].text}" if sid in stories else f"- {sid}" for sid in sc.story_ids] + [""]
        out += ["**States**", ""]
        for st in sc.states:
            met = f" *(criteria: {', '.join(st.criteria)})*" if st.criteria else ""
            out.append(f"- **{st.name}.** {st.description}{met}")
        out += ["", "**Components**", "", "| Component | Name | Shows | Actions | Shown in |", "| --- | --- | --- | --- | --- |"]
        for c in sc.components:
            out.append(f"| {c.type} | {_cell(c.name)} | {_cell('; '.join(c.shows))} | {_cell('; '.join(c.actions))} | {_cell(', '.join(c.shown_in) or 'every state')} |")
        out.append("")

    out += ["## Messages", ""]
    if not spec.messages:
        out += ["No message criteria, so no message templates.", ""]
    for m in spec.messages:
        out += [f"### {m.id}: {m.name}", "", f"- **Channel:** {m.channel}", f"- **To:** {m.recipient}",
                f"- **Trigger:** {m.trigger}", f"- **Timing:** {m.timing}",
                f"- **Satisfies:** {', '.join(m.criteria) or 'nothing'}", "", "> " + " ".join(m.text.split()), ""]

    criteria = {c.id: c for c in spec.criteria}
    out += ["## Behind the scenes", "",
            "Nothing a user sees. These criteria are checked in logs, reports or load tests, not on a screen. They are not uncovered.", ""]
    system = [c for c in spec.criteria if c.surface == "system"]
    notes = {n.criterion: n for n in spec.behind_the_scenes}
    if not system:
        out += ["No system criteria.", ""]
    for c in system:
        note = notes.get(c.id)
        out += [f"### {c.id}", "", c.text, "", f"**How it would be tested.** {note.how_tested.strip() if note else 'No test approach was written.'}", ""]

    out += ["## Flows", ""]
    shown: set[str] = set()
    for s in spec.stories:
        out += [f"### {s.id}: {s.text}", ""]
        flow = spec.flow_for(s.id)
        if flow is None:
            out += ["No flow was written for this story.", ""]
        else:
            out += ["```mermaid", mermaid_for(flow, spec), "```", ""]
            for n, step in enumerate(flow.steps, start=1):
                out.append(f"{n}. On {_name(step.screen, spec)}: {step.action}. Next: {_name(step.next_screen, spec)}"
                           + (f", {step.next_state} state" if step.next_state else "") + _met(step))
            for branch in flow.branches:
                out += ["", f"*If {branch.condition} (from step {branch.at_step}):*", ""]
                for n, step in enumerate(branch.steps, start=1):
                    out.append(f"{n}. On {_name(step.screen, spec)}: {step.action}. Next: {_name(step.next_screen, spec)}"
                               + (f", {step.next_state} state" if step.next_state else "") + _met(step))
        if s.feature_id not in shown:  # a feature's criteria are listed once, under its first story
            shown.add(s.feature_id)
            out += ["", f"*Criteria of {s.feature_id}, and where each one is covered:*", ""]
            out += [f"- {c.id} ({c.surface}): {c.text}" for c in criteria.values() if c.feature_id == s.feature_id]
        out.append("")
    return "\n".join(out)


def _name(screen_id: str, spec: DesignSpec) -> str:
    screen = spec.screen(screen_id)
    return f"{screen.name} ({screen_id})" if screen else screen_id


def _met(step: FlowStep) -> str:
    return f" *(criteria: {', '.join(step.criteria)})*" if step.criteria else ""


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")

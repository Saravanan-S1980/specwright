"""The design fix loop: failed code checks and design-critic flags go back to the writer, then both run again. Session 23, ADR 0032.

    design ──► code checks + design critic ──► nothing flagged? ──yes──► done
                     │ something is
                     ▼
        send the failed checks and the critic's flags, with the whole design, to the writer (Sonnet)
                     │  it answers with ONLY the items it changed
                     ▼
        apply them in code ──► code checks + critic again ──► fewer problems? keep it : throw it away

It runs at most `settings.design_fix_rounds` times (two). This is the same shape as the PRD's fix loop
(prd_fix.py). A critic flag is treated exactly like a failed check: a line of text saying what is wrong,
sent to the writer, and counted afterwards. "Did it help?" has a number: check problems plus critic flags and
criteria nobody reviewed. A round is KEPT only if that number goes down and the code checks don't get worse.
A round that makes things worse, or no better, is reverted, and that is recorded.

The critic is a function passed in (`review`), not an import, so this module has no idea which model judges.
Its answer is a model's opinion, so the number can move between runs for reasons that have nothing to do with the
fix. That is why the code checks may never get worse: a structural fault is a fact, a flag is a claim.

What the loop can't do, on purpose: change a story or a criterion, change a criterion's surface, or invent a way
to satisfy a criterion. A flag means no flow lets a user do the Then. The writer may add the steps that do it, such
as an edit-and-save step in a story's flow. A criterion no screen or template can honestly show stays flagged, and
the PM sees that. A loop that tagged it anyway would turn an honest gap into a hidden one.
"""

import re
from pathlib import Path
from typing import Callable

from pydantic import BaseModel, ConfigDict, Field

from app.agents.design_critic import DesignReport, Finding
from app.config import settings
from app.design_system import describe, describe_channels
from app.llm import StructuredOutputError, call_structured
from app.stages.design import (
    Component, DesignFixRound, DesignSpec, Flow, Message, Screen, ScreenState, SystemCheck, _json, run_code_checks,
)
from app.stages.prd import CheckResult

PROMPT_DIR = Path(__file__).parent.parent / "prompts"
Review = Callable[[DesignSpec], DesignReport]  # reads a design and flags criteria it doesn't satisfy (agents/design_critic.py)
SCREEN_ID = re.compile(r"^SC-\d+$")
MESSAGE_ID = re.compile(r"^MSG-\d+$")


def available_prompts() -> list[str]:
    return sorted(p.stem for p in PROMPT_DIR.glob("design_fix_v*.md"))


def load_prompt(version: str | None = None) -> str:
    version = version or settings.design_fix_prompt
    if version not in available_prompts():  # only files we ship, so no "../../x"
        raise ValueError(f"Unknown prompt {version!r}. Choose from {available_prompts()}")
    return (PROMPT_DIR / f"{version}.md").read_text(encoding="utf-8")


def load_shown_in_prompt(version: str | None = None) -> str:
    version = version or settings.design_fix_shown_in_prompt
    known = sorted(p.stem for p in PROMPT_DIR.glob("design_fix_shown_in_v*.md"))
    if version not in known:
        raise ValueError(f"Unknown prompt {version!r}. Choose from {known}")
    return (PROMPT_DIR / f"{version}.md").read_text(encoding="utf-8")


# A component as the fix writer answers it: no `shown_in` (ADR 0043).
#
#     DesignFixes holds screens, flows, messages and notes in one strict tool schema, and that schema was already at the API's
#     grammar size limit: adding even one required string to it made the API refuse the call as "too large". So the fix writer
#     does not write `shown_in`. When a fix replaces a screen, `apply_fixes` copies each component's `shown_in` over from the
#     screen it replaces, matching by name. A component the fix adds is in every state.
#     
class FixComponent(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # tests and code may pass a full Component; its shown_in is ignored here

    type: str = Field(description="One name from the design system")
    name: str = Field(min_length=1, description="What this one is, e.g. 'Profile list'")
    shows: list[str] = Field(description="The data it shows, one short phrase each")
    actions: list[str] = Field(description="The actions it offers the user, one short phrase each")


# A screen as the fix writer answers it: a Screen whose components are FixComponents.
class FixScreen(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str = Field(min_length=1)
    purpose: str = Field(min_length=1)
    persona: str = Field(min_length=1)
    story_ids: list[str]
    states: list[ScreenState]
    components: list[FixComponent]


class DesignFixes(BaseModel):
    """What the writer answers: only the items it changed or added, each in full."""

    screens: list[FixScreen] = Field(default_factory=list, description="A screen with its id. Replaces that screen, or adds it")
    flows: list[Flow] = Field(default_factory=list, description="A flow with its story_id. Replaces every flow for that story")
    messages: list[Message] = Field(default_factory=list, description="A template with its id. Replaces that template, or adds it")
    behind_the_scenes: list[SystemCheck] = Field(default_factory=list, description="An entry with its criterion. Replaces that entry, or adds it")


class ShownInChange(BaseModel):
    """One component's new `shown_in`. Small on purpose: this is the whole schema of its own call (see ShownInFixes)."""

    screen: str = Field(description="The screen's ID, like SC-3")
    component: str = Field(description="The component's name, copied exactly")
    shown_in: list[str] = Field(description="The component's new complete list of state names. [] means every state")


class ShownInFixes(BaseModel):
    """What the writer answers when `shown_in` needs correcting. A call of its own, because DesignFixes has no room for it (ADR 0043)."""

    changes: list[ShownInChange] = Field(default_factory=list)


def is_shown_in_problem(problem: str) -> bool:
    """The component check's `shown_in` lines (an unknown state name, a state with nothing on screen) all say `shown_in`."""
    return "shown_in" in problem


def split_shown_in(failed: list[CheckResult]) -> tuple[list[CheckResult], list[str]]:
    """(the failed checks without their shown_in lines, the shown_in lines). A check left with no problems is dropped."""
    rest, shown = [], []
    for c in failed:
        keep = [p for p in c.problems if not is_shown_in_problem(p)]
        shown += [p for p in c.problems if is_shown_in_problem(p)]
        if keep:
            rest.append(c.model_copy(update={"problems": keep}))
    return rest, shown


def build_shown_in_brief(spec: DesignSpec, problems: list[str]) -> str:
    """The shown_in writer's input: the faults, and only the screens they name, each with its states and its components' current lists."""
    named = [s for s in spec.screens if any(s.id in p for p in problems)] or spec.screens
    screens = [{"id": s.id, "name": s.name, "states": [{"name": st.name, "description": st.description} for st in s.states],
                "components": [{"name": c.name, "type": c.type, "shown_in": c.shown_in} for c in s.components]} for s in named]
    return f"<problems>\n{_json(problems)}\n</problems>\n\n<screens>\n{_json(screens)}\n</screens>"


def build_brief(spec: DesignSpec, failed: list[CheckResult], flags: list[Finding] | None = None) -> str:
    """The writer's input: the failed checks and the critic's flags first, then everything it may need to fix them."""
    checks = [{"check": c.name, "problems": c.problems} for c in failed]
    flagged = [{"criterion": f.criterion, "surface": next((c.surface for c in spec.criteria if c.id == f.criterion), None),
                "text": f.text, "why_flagged": f.reason} for f in flags or []]
    stories = [{"id": s.id, "story": s.text} for s in spec.stories]
    criteria = [{"id": c.id, "surface": c.surface, "given": c.given, "when": c.when, "then": c.then} for c in spec.criteria]
    design = {
        "screens": [s.model_dump(mode="json") for s in spec.screens],
        "flows": [f.model_dump(mode="json") for f in spec.flows],
        "messages": [m.model_dump(mode="json") for m in spec.messages],
        "behind_the_scenes": [n.model_dump(mode="json") for n in spec.behind_the_scenes],
    }
    return (f"<failed_checks>\n{_json(checks)}\n</failed_checks>\n\n<critic_flags>\n{_json(flagged)}\n</critic_flags>\n\n"
            f"<stories>\n{_json(stories)}\n</stories>\n\n"
            f"<criteria>\n{_json(criteria)}\n</criteria>\n\n<design>\n{_json(design)}\n</design>\n\n"
            f"<design_system>\n{describe()}\n</design_system>\n\n<channels>\n{describe_channels()}\n</channels>")


def apply_fixes(spec: DesignSpec, fixes: DesignFixes, shown_in: ShownInFixes | None = None) -> tuple[DesignSpec, dict[str, int], list[str]]:
    """Put the writer's items into a COPY of the design. Returns (the copy, how many of each kind, items code refused).

    Screens and messages are matched by ID, flows by story, notes by criterion. A match is replaced and anything
    else is added. A screen or message whose ID isn't of the form SC-n or MSG-n is refused: code makes those IDs.
    """
    new = spec.model_copy(deep=True)
    changed = {"screens": 0, "flows": 0, "messages": 0, "behind_the_scenes": 0, "shown_in": 0}
    ignored: list[str] = []

    for fixed in fixes.screens:
        if not SCREEN_ID.match(fixed.id):
            ignored.append(f"screen {fixed.id!r}")
            continue
        old = next((x for x in spec.screens if x.id == fixed.id), None)
        kept_shown_in = {c.name: c.shown_in for c in old.components} if old else {}
        s = Screen(**fixed.model_dump(exclude={"components"}),
                   components=[Component(**c.model_dump(), shown_in=kept_shown_in.get(c.name, [])) for c in fixed.components])
        new.screens = [s if x.id == s.id else x for x in new.screens]
        if not any(x.id == s.id for x in spec.screens):
            new.screens.append(s)
        changed["screens"] += 1
    for m in fixes.messages:
        if not MESSAGE_ID.match(m.id):
            ignored.append(f"message {m.id!r}")
            continue
        new.messages = [m if x.id == m.id else x for x in new.messages]
        if not any(x.id == m.id for x in spec.messages):
            new.messages.append(m)
        changed["messages"] += 1
    replaced = {f.story_id for f in fixes.flows}
    if replaced:
        # Every old flow for the story goes (that also removes a duplicate), and the new one takes its place in the list.
        new.flows = [f for f in new.flows if f.story_id not in replaced] + list({f.story_id: f for f in fixes.flows}.values())
        changed["flows"] = len(replaced)
    for change in (shown_in.changes if shown_in else []):  # after the screens, so a correction wins over a value carried across a replaced screen
        screen = new.screen(change.screen)
        target = next((c for c in screen.components if c.name == change.component), None) if screen else None
        if target is None:
            ignored.append(f"shown_in for {change.screen} {change.component!r}: no such component")
        elif target.shown_in != change.shown_in:
            target.shown_in = change.shown_in
            changed["shown_in"] += 1
    noted = {n.criterion for n in fixes.behind_the_scenes}
    if noted:
        new.behind_the_scenes = [n for n in new.behind_the_scenes if n.criterion not in noted] + list(
            {n.criterion: n for n in fixes.behind_the_scenes}.values())
        changed["behind_the_scenes"] = len(noted)
    return new, {k: v for k, v in changed.items() if v}, ignored


def count_problems(checks: list[CheckResult]) -> int:
    return sum(len(c.problems) for c in checks)


def count_critic(report: DesignReport | None) -> int:
    """Flags plus criteria nobody judged. An unreviewed criterion counts, so a review that fails can't look like a win."""
    return len(report.flagged) + len(report.unreviewed) if report else 0


def run_fix_loop(
    spec: DesignSpec, *, review: Review | None = None, model: str | None = None, prompt_version: str | None = None,
    max_rounds: int | None = None,
) -> tuple[DesignSpec, DesignReport | None]:
    """Fix failed checks and critic flags, at most `max_rounds` times.

    Returns (the design as a copy with `fix_rounds` filled in, the critic's report on THAT design, or None if no `review`
    was given). The report is of the kept design, never of a candidate that was thrown away.
    Never raises. A writer call that fails ends the loop and is recorded as `writer_error`.
    """
    model = model or settings.model_main
    max_rounds = settings.design_fix_rounds if max_rounds is None else max_rounds
    system = load_prompt(prompt_version) if max_rounds > 0 else ""
    current = spec.model_copy(deep=True)
    current.fix_rounds = []
    checks = run_code_checks(current)
    report = review(current) if review else None

    for n in range(1, max_rounds + 1):
        failed = [c for c in checks if not c.passed]
        flags = report.flagged if report else []
        if not failed and not flags:
            break
        # `shown_in` faults go to a small call of their own: DesignFixes has no room for the field (ADR 0043). Everything else goes as before.
        main_failed, shown_problems = split_shown_in(failed)
        before = count_problems(checks) + count_critic(report)
        round_ = DesignFixRound(
            round=n, failed_checks=[c.name for c in failed], flagged=[f.criterion for f in flags],
            problems=[p for c in failed for p in c.problems] + [f"{f.criterion} (critic): {f.reason}" for f in flags],
            problems_before=before, problems_after=before, critic_before=count_critic(report), critic_after=count_critic(report),
            outcome="writer_error")
        fixes, shown_fixes = DesignFixes(), None
        try:
            if main_failed or flags:
                fixes = call_structured(model=model, system=system, user=build_brief(current, main_failed, flags), output_model=DesignFixes)
            if shown_problems:
                shown_fixes = call_structured(model=model, system=load_shown_in_prompt(), user=build_shown_in_brief(current, shown_problems),
                                              output_model=ShownInFixes)
        except StructuredOutputError as exc:
            round_.error = str(exc)
            current.fix_rounds.append(round_)
            break
        candidate, changed, ignored = apply_fixes(current, fixes, shown_fixes)
        round_.changed, round_.ignored = changed, ignored
        candidate_checks = run_code_checks(candidate)
        checks_after = count_problems(candidate_checks)
        checks_ok = checks_after <= count_problems(checks)  # a fix may never make the structure worse
        candidate_report, critic_after = report, round_.critic_before
        if changed and checks_ok and review:
            # Only worth an Opus review if the writer changed something and kept the structure sound.
            candidate_report = review(candidate)
            critic_after = count_critic(candidate_report)
        after = checks_after + critic_after
        round_.problems_after, round_.critic_after = after, critic_after
        if changed and checks_ok and after < before:  # only a real improvement is kept
            round_.outcome = "kept"
            rounds = current.fix_rounds + [round_]
            current, checks, report = candidate, candidate_checks, candidate_report
            current.fix_rounds = rounds
        else:
            round_.outcome = "reverted"
            current.fix_rounds.append(round_)
    return current, report

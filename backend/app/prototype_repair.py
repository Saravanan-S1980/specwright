"""The prototype repair loop, the parts that need no model, no browser and no SDK. Session 28, ADR 0041.

The builder agent stops when it thinks it is done. Session 27 showed that two builds from the same design failed in opposite
ways: one passed every code check but had dead links (buttons under a modal that opens on load), the other completed every flow
but left criteria untagged. Each check caught what the other missed. So after the agent stops we run BOTH (the code checks and
the click-through), and if anything failed we resume the same agent with the exact failures. Up to two rounds.

    agent stops ──► code checks + click-through ──► failures?
                                                       │ yes
                      resume the same agent with each failure, listed ◄─┘
                                                       │
                      agent fixes and rebuilds ──► checks + click-through again
                                                       │
                      fewer failures and nothing newly broken?  keep : put the old build back

This module holds what can be tested in plain Python:
- `Failure`: one thing that is wrong, with a stable `key`, so two runs of the checks can be compared item by item.
- `judge_round`: keep a round or restore the build from before it.
- `repair_message`: the words the agent is resumed with.
- The records saved on the build report (`Standing`, `BuildRound`, `ClickThroughSummary`).
"""

from typing import Literal

from pydantic import BaseModel, Field

FailureKind = Literal["build", "route", "step_untagged", "dead_link", "missing_step", "story_untagged", "criterion_untagged", "network", "click_through_unavailable",
                    "component_state", "state_check_unavailable", "unlabeled_control", "label_check_unavailable"]
BuildStatus = Literal["ready", "needs_review"]

# The kinds an agent can do something about. "click_through_unavailable" is our tooling (no browser), not the prototype.
FIXABLE: set[str] = {"build", "route", "step_untagged", "dead_link", "missing_step", "story_untagged", "criterion_untagged", "network", "component_state", "unlabeled_control"}
MAX_LISTED = 40  # per kind, so one very broken build can't make the message huge


class Failure(BaseModel):
    """One thing that is wrong with a build.

    `key` is what makes two runs comparable: `step:FT-1.S1:2` is the same failure whether it is "no element has this tag",
    "the element is covered" or "the click lands on the wrong screen". A step that goes from missing to dead is still one
    failing step, not one fixed and one new.
    """

    key: str
    kind: FailureKind
    id: str
    detail: str = ""


class ClickProblem(BaseModel):
    """A step the click-through could not follow."""

    id: str
    screen: str
    action: str
    next_screen: str
    status: Literal["dead", "missing"]
    reason: str


class ClickThroughSummary(BaseModel):
    """The click-through of one build, small enough to save: the numbers, and only the steps that did not work."""

    ran: bool = True
    error: str | None = None  # why it could not run (no browser, no dist/)
    flows_total: int = 0
    flows_completed: int = 0
    steps_total: int = 0
    steps_ok: int = 0
    dead_links: int = 0
    missing_steps: int = 0
    state_mismatches: int = 0
    problems: list[ClickProblem] = Field(default_factory=list)


class Standing(BaseModel):
    """What the checks said at one moment, as numbers. Saved before and after each round."""

    checks_passed: int = 0
    checks_total: int = 0
    click_through_ran: bool = False
    dead_links: int = 0
    missing_steps: int = 0
    flows_completed: int = 0
    flows_total: int = 0
    failures: int = 0  # the number the keep-or-restore rule compares


class BuildRound(BaseModel):
    """One run of the agent and what the checks said after it. Round 0 is the first build; rounds 1 and 2 are repairs."""

    round: int
    before: Standing | None = None  # None for round 0: nothing came before it
    after: Standing
    kept: bool = True
    reason: str = ""
    failures_sent: int = 0  # how many failures the agent was told about (0 for round 0)
    turns: int = 0
    tool_calls: int = 0
    cost_usd: float = 0.0
    duration_s: float = 0.0
    stop_reason: str = ""
    error: str | None = None


def build_status(build_passed: bool, all_checks_passed: bool, click: ClickThroughSummary | None) -> BuildStatus:
    """THE GATE. `ready` only when the build passes, every code check passes and the click-through ran with 0 dead links."""
    ok = build_passed and all_checks_passed and click is not None and click.ran and click.dead_links == 0
    return "ready" if ok else "needs_review"


def judge_round(before: list[Failure], after: list[Failure]) -> tuple[bool, str]:
    """Keep a repair round or put the build from before it back. Returns (keep, reason).

    Keep only if the total dropped AND nothing that was fine now fails. Why both: an agent that fixes three tags and breaks two
    routes has a lower total and a worse prototype. Why the total at all: a round that changes nothing is not worth keeping.
    The one exception: if the build did not pass before, the click-through could not run, so its failures were never counted. A
    build that passes now is progress, even though the click-through then finds failures it could not look for earlier.
    """
    was, now = {f.key for f in before}, {f.key for f in after}
    if "build" in was and "build" not in now:
        return True, "The build passes now. (It did not before, so the click-through could not run then and its failures were not counted.)"
    broke = sorted(now - was)
    if broke:
        shown = ", ".join(broke[:5]) + (f" and {len(broke) - 5} more" if len(broke) > 5 else "")
        return False, f"{len(broke)} thing(s) that were fine now fail ({shown}). Restored the build from before the round."
    if len(now) < len(was):
        return True, f"Failures dropped from {len(was)} to {len(now)} and nothing new broke."
    return False, f"Failures did not drop ({len(was)} before, {len(now)} after). Restored the build from before the round."


def _list(ids: list[str]) -> str:
    return ", ".join(ids[:MAX_LISTED]) + (f" and {len(ids) - MAX_LISTED} more" if len(ids) > MAX_LISTED else "")


def repair_message(failures: list[Failure], *, round_no: int, rounds_allowed: int, restored: str = "") -> str:
    """What the agent is resumed with: every failure, exactly. It already knows the design, its own code and the rules.

    The detail text came from our checks (and, for a dead link, from the browser), and the step's action text came from the
    design, which the system prompt already tells the agent is data.
    """
    by_kind: dict[str, list[Failure]] = {}
    for f in failures:
        by_kind.setdefault(f.kind, []).append(f)
    out = [f"Repair round {round_no} of {rounds_allowed}. After you stopped, our code checks and a click-through in a real browser ran on your build. "
           f"{len(failures)} thing(s) failed. Fix them all in src/, then run `npm run build` until it passes."]
    if restored:
        out.append(restored)
    if "build" in by_kind:
        out.append("## The build fails\n" + by_kind["build"][0].detail)
    if "route" in by_kind:
        out.append("## Screens with no route (write each path as a string literal, like path=\"/SC-3\")\n" + _list([f.id for f in by_kind["route"]]))
    if "dead_link" in by_kind:
        lines = [f"- `{f.id}`: {f.detail}" for f in by_kind["dead_link"][:MAX_LISTED]]
        out.append("## Dead links: a person following the flow cannot click these steps, or the click goes to the wrong screen\n" + "\n".join(lines)
                   + "\nMake the element visible and clickable in the screen's first state, with nothing on top of it (an overlay or a modal that is open "
                     "when the screen loads covers what is under it), and make the click go to the step's `next_screen`.")
    missing = by_kind.get("missing_step", []) + by_kind.get("step_untagged", [])
    if missing:
        out.append("## Flow steps with no element carrying their data-step (add a clickable element with the tag written as a literal)\n" + _list([f.id for f in missing]))
    if "story_untagged" in by_kind:
        out.append("## Stories that appear in no data-story attribute\n" + _list([f.id for f in by_kind["story_untagged"]]))
    if "criterion_untagged" in by_kind:
        out.append("## Criteria that appear in no data-ac attribute (add them to the element that shows them, as literals)\n" + _list([f.id for f in by_kind["criterion_untagged"]]))
    if "component_state" in by_kind:
        lines = [f"- {f.id}: {f.detail}" for f in by_kind["component_state"][:MAX_LISTED]]
        out.append("## Components drawn in the wrong states (a component with `shown_in` in design.json is in those states and in no others)\n" + "\n".join(lines)
                   + "\nLeave the component out of the page in the other states (do not just hide it), and give it `data-component=\"<its name>\"` as a literal.")
    if "unlabeled_control" in by_kind:
        lines = [f"- {f.id}: {f.detail}" for f in by_kind["unlabeled_control"][:MAX_LISTED]]
        out.append("## Buttons and links a person cannot read (every button and link needs text that stands out from what is behind it, or an aria-label)\n" + "\n".join(lines)
                   + "\nWhen two Tailwind classes set the same property (`bg-white` and `bg-indigo-600`), the one defined later in the CSS wins, not the one written later in `className`: "
                     "write only one background class, and make the text colour contrast with it.")
    if "network" in by_kind:
        out.append("## Network calls and external URLs in src/ (remove them)\n" + "\n".join(f"- {f.detail}" for f in by_kind["network"][:MAX_LISTED]))
    out.append("Keep everything that already works: do not remove tags, routes or flow elements. When the build passes, stop with a one-line summary.")
    return "\n\n".join(out)

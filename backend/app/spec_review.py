"""Reviewing a spec from chat. Session 38, ADR 0052.

The web app reviews a spec by clicking. Claude Desktop reviews it through tools, and a tool is easier to wave through than a
button, so the rules here make skimming hard and leave a record of every choice:

- **A line has one number.** The proposals of a spec, counted in document order from 1 (`proposals`). The Word table, the chat
  tools and `get_spec_review` all use that number, so "line 7" can't mean two things. It is stable for one spec version.
- **One line at a time, or one section's defaults at a time.** `review_by_number` takes one number. `accept_section` takes one
  section name, and refuses anything that isn't exactly one (a list, "all", an unknown word). Nothing here accepts every
  section in one call, the same rule as the web app's (specs.py).
- **Accepting names what is open.** `accept_named` refuses while any proposal is open, and the message lists each one by number.
- **Every review says "via chat"** (`CHAT`). The web app records "web". Both go in the same review rows, so the decisions
  log shows who decided and how, with no second copy.

Nothing here decides anything. It turns a person's words, relayed by Claude, into the same store calls the web app makes.
"""

from pydantic import BaseModel

from app.specs import (
    ACTIONS, SpecNotAcceptableError, SpecRecord, SpecReviewError, SpecStore, ReviewLine,
)
from app.stages.specify import SECTIONS, TITLES

CHAT = "via chat"  # the `reviewed_by` and `accepted_by` of everything done through these tools
MAX_NAMED = 40  # an "open lines" message names this many, then counts the rest, so one reply stays readable
MAX_SHOWN_CHARS = 240  # a line is cut to this when shown in a list, because a list is for finding the line, not for reading it all


class OpenLine(BaseModel):
    """One proposal, as a person is shown it: its number, how it is reviewed, what it says and why the writer proposed it."""

    number: int
    ref: str  # where it sits in the spec ("solution_details.business_rules.2"); the number is what a person uses
    section: str  # a key of SECTIONS
    section_title: str
    kind: str  # decision, question, check or default
    text: str
    reason: str
    status: str  # pending, confirmed, edited or rejected


def proposals(record: SpecRecord) -> list[ReviewLine]:
    """The lines a person decides about, in document order. A line's number is its place here, counted from 1."""
    return [l for l in record.lines if l.basis == "proposed"]


def _item(number: int, line: ReviewLine) -> OpenLine:
    return OpenLine(number=number, ref=line.ref, section=line.section, section_title=TITLES[line.section], kind=line.weight,
                    text=line.text, reason=line.rationale, status=line.status)


def review_items(record: SpecRecord, *, only_open: bool = True) -> list[OpenLine]:
    """The proposals with their numbers. By default only the ones nobody has reviewed yet."""
    return [_item(n, l) for n, l in enumerate(proposals(record), start=1) if not only_open or l.status == "pending"]


def line_at(record: SpecRecord, number: int) -> ReviewLine:
    """The proposal with this number, or a SpecReviewError that says what the numbers are."""
    found = proposals(record)
    if isinstance(number, bool) or not isinstance(number, int) or not 1 <= number <= len(found):
        scope = f"between 1 and {len(found)}" if found else "none: this spec has no proposals"
        raise SpecReviewError(f"{record.feature_id} spec version {record.version} has no line {number!r}. Line numbers are {scope}. "
                              "Call get_spec_review to see them.")
    return found[number - 1]


def _cut(text: str) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= MAX_SHOWN_CHARS else flat[: MAX_SHOWN_CHARS - 1].rstrip() + "…"


# ---- one line ------------------------------------------------------------------------------

def review_by_number(specs: SpecStore, project_id: str, feature_id: str, number: int, action: str, text: str | None = None) -> tuple[SpecRecord, OpenLine]:
    """Confirm, edit or reject ONE proposal of the feature's newest spec, saved as "via chat".

    action: confirm, edit or reject. `text` is the person's new wording for an edit. For a reject it is an optional one-line
    reason, because the store keeps a reason for a rejection and has no other use for text there. A confirm takes none.
    Raises SpecNotFoundError, or SpecReviewError with a message Claude can read out.
    """
    record = specs.latest(project_id, feature_id)
    line = line_at(record, number)
    if action not in ACTIONS:
        raise SpecReviewError(f"The action must be one of {', '.join(ACTIONS)}, not {action!r}.")
    if action == "confirm" and (text or "").strip():
        raise SpecReviewError("A confirm takes no text, so your words aren't dropped. To change the wording, use edit with the new text.")
    updated = specs.review(project_id, feature_id, record.version, line.ref, action,
                           text=text if action == "edit" else None, reason=text if action == "reject" else None, by=CHAT)
    return updated, _item(number, next(l for l in proposals(updated) if l.ref == line.ref))


# ---- one section's defaults --------------------------------------------------------------------

def accept_section(specs: SpecStore, project_id: str, feature_id: str, section: str) -> tuple[SpecRecord, list[OpenLine]]:
    """Accept the unreviewed DEFAULTS of exactly one section of the newest spec. Returns the record and the lines it accepted.

    `section` must be one key of SECTIONS. A list, a comma, "all" or an unknown word is refused with the valid names, so a single
    call can never reach more than one section. Decisions, questions and checks are never touched (specs.py).
    """
    if not isinstance(section, str) or section.strip() not in SECTIONS:
        raise SpecReviewError(f"Name exactly one section: {', '.join(SECTIONS)}. Got {section!r}. Defaults are accepted one section "
                              "at a time, after you have looked at that section's defaults.")
    section = section.strip()
    before = specs.latest(project_id, feature_id)
    waiting = {i.ref for i in review_items(before) if i.kind == "default" and i.section == section}
    updated = specs.accept_defaults(project_id, feature_id, before.version, section, CHAT)
    done = [i for i in review_items(updated, only_open=False) if i.ref in waiting]
    return updated, done


# ---- accepting the spec ------------------------------------------------------------------------

def open_lines_message(record: SpecRecord) -> str:
    """Every open proposal by number, kind and text, for a refusal. Empty when nothing is open."""
    open_ = review_items(record)
    if not open_:
        return ""
    named = "; ".join(f"line {i.number} ({i.kind}, {i.section_title}): {_cut(i.text)}" for i in open_[:MAX_NAMED])
    more = f"; and {len(open_) - MAX_NAMED} more" if len(open_) > MAX_NAMED else ""
    return (f"{len(open_)} {'line is' if len(open_) == 1 else 'lines are'} still open: {named}{more}. "
            "Decisions, questions and checks are reviewed one by one (review_spec_line). Defaults are reviewed one by one too, "
            "or one section at a time (accept_section_defaults).")


def accept_named(specs: SpecStore, project_id: str, feature_id: str) -> SpecRecord:
    """Accept the feature's newest spec as "via chat". Refuses, naming every open line, while anything is open.

    Accepting a spec that is already accepted changes nothing. A failed code check or an unread evidence line also refuses
    (the same rule as the web app), and is named after the open lines.
    """
    record = specs.latest(project_id, feature_id)
    if not record.accepted:
        reasons = [m for m in (open_lines_message(record),) if m] + record.check_blockers
        if reasons:
            raise SpecNotAcceptableError(
                f"{feature_id} spec version {record.version} can't be accepted yet, and nothing was accepted. "
                + " ".join(f"({n}) {r}" for n, r in enumerate(reasons, start=1)))
    return specs.accept(project_id, feature_id, record.version, CHAT)

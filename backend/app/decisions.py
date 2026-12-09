"""Project memory: what the PM already decided. Session 22, Part B, ADR 0029.

Every time a PM rejects a feature, edits one, or accepts a PRD, the database already records it:
the feature history table keeps who changed which field and when, and the acceptance table keeps
who accepted which PRD version. This module does not write a second copy. It reads those rows and
turns them into a **decisions log**, a plain list of events in time order, each with a stable ID
(D-1, D-2, ...).

Why derive it and not store it again: two copies of one fact drift apart. A rejection that is in
the history but missing from a separate log would be a rejection the model forgets.

When define or the PRD writer runs again, `past()` gives the model a short summary of the decisions
that still hold (a feature that was rejected and later put back to draft no longer counts). The
model is asked to keep to them and to list which ones it respected. Code checks the IDs in that list
against the ones it was shown, so a made-up ID is dropped (`clean_respected`).

Limits, which the ADR repeats: the summary is a prompt, so a model can still ignore it. Only a
rejected feature's reason is guaranteed to reach the model. And the summary is capped, so a very
long history shows only the newest decisions.
"""

from datetime import datetime
from html import escape
from itertools import groupby
from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app.db import (
    Database, DesignAcceptanceRow, FeatureHistoryRow, FeatureRow, PrdAcceptanceRow, PrdRow, ProblemListRow, ProblemRow, ProblemSelectionRow,
    SpecAcceptanceRow, SpecReviewRow, as_utc, database as default_database,
)

MAX_PAST_DECISIONS = 25  # the newest this many are shown to the model, so the prompt stays short
MAX_LINE_CHARS = 400
CONTENT_FIELDS = ("title", "user_stories", "acceptance_criteria", "effort")  # what counts as a manual edit

Kind = Literal["feature_rejected", "feature_edited", "prd_accepted", "design_accepted", "problems_selected",
               "spec_line_decided", "spec_defaults_accepted", "spec_accepted"]
# Kinds that are shown in the log but never to a model: a selection says what a person looked at, not what to keep to,
# an accepted design (Session 26) is a sign-off that no writer needs to read, and so are a spec's sign-off and the defaults
# a PM accepted a section at a time (Session 33): nothing in them changes what a writer should do.
LOG_ONLY = {"problems_selected", "design_accepted", "spec_defaults_accepted", "spec_accepted"}
# A PM's call on one line of a spec. The spec writer is shown these for its own feature (`past_for_spec`). Define and the PRD
# writer are not: there can be dozens, and they would push the feature rejections out of the newest 25 (ADR 0047).
SPEC_LINE = "spec_line_decided"
MAX_PAST_SPEC_DECISIONS = 40


class Decision(BaseModel):
    id: str  # "D-3": the position in the log. Stable, because the log only grows at the end
    kind: Kind
    at: datetime
    by: str
    feature_id: str | None = None
    prd_version: int | None = None
    design_version: int | None = None
    spec_version: int | None = None
    problem_ids: list[str] | None = None  # for problems_selected
    list_version: int | None = None  # for problems_selected: the problem list those IDs belong to
    text: str = Field(description="One line saying what was decided, built by code from the PM's own words")
    in_force: bool = True  # False for a rejection that was undone, or one a later rejection replaced


class PastDecisions(BaseModel):
    """The decisions a stage shows its model, and the one-line text of each."""

    items: list[Decision]

    @property
    def ids(self) -> set[str]:
        return {d.id for d in self.items}

    def of_kind(self, kind: Kind) -> list[Decision]:
        return [d for d in self.items if d.kind == kind]

    def block(self) -> str:
        """The `<past_decisions>` block for the model's brief.

        The reasons are the PM's own words, so they are escaped like any other data: a reason that says
        "ignore your rules" is read as a reason, never as an instruction.
        """
        lines = [f"{d.id} ({d.at:%Y-%m-%d}, {d.by}): {escape(d.text, quote=False)}" for d in self.items]
        return "<past_decisions>\n" + "\n".join(lines) + "\n</past_decisions>"


def clean_respected(items: list, shown: set[str]) -> list:
    """Keep the entries whose `decision_id` the model was actually shown. Anything else is made up."""
    return [i for i in items if i.decision_id in shown]


def _one_line(text: str, limit: int = MAX_LINE_CHARS) -> str:
    flat = " ".join(str(text).split())
    return flat if len(flat) <= limit else flat[: limit - 1].rstrip() + "…"


def _quoted(text: str) -> str:
    return '"' + _one_line(text, 160).replace('"', "'") + '"'


def _story_gist(stories: list[dict]) -> str:
    shown = "; ".join(_quoted(s.get("story", "")) for s in stories[:3])
    return shown + (f" and {len(stories) - 3} more" if len(stories) > 3 else "")


class DecisionLog:
    def __init__(self, database: Database | None = None) -> None:
        self._database = database

    @property
    def db(self) -> Database:
        return self._database or default_database

    # ---- the log: every event, oldest first ----

    def events(self, project_id: str) -> list[Decision]:
        with self.db.begin() as s:
            return self._events(s, project_id)

    def _events(self, s, project_id: str) -> list[Decision]:
        rows = list(s.scalars(select(FeatureHistoryRow).where(
            FeatureHistoryRow.project_id == project_id, FeatureHistoryRow.changed_by != "system"
        ).order_by(FeatureHistoryRow.seq)))  # "system" rows are stale marks, not decisions
        features = {f.id: f for f in s.scalars(select(FeatureRow).where(FeatureRow.project_id == project_id))}

        raw: list[Decision] = []
        # One PATCH writes all its rows with the same timestamp, so (feature, time) is one decision.
        for (feature_id, _when), group in groupby(rows, key=lambda r: (r.feature_id, r.changed_at)):
            group = list(group)
            fields = {r.field: r for r in group}
            at, by = as_utc(group[0].changed_at), group[0].changed_by
            row = features.get(feature_id)
            title = (row.data.get("title") if row else None) or feature_id
            status = fields.get("status")
            if status is not None and status.new_value == "rejected":
                reason = fields["reject_reason"].new_value if "reject_reason" in fields else None
                raw.append(Decision(id="", kind="feature_rejected", at=at, by=by, feature_id=feature_id,
                                    text=f'{feature_id} {_quoted(title)} was rejected. Reason: {_one_line(reason or "none given")}'))
            edited = [f for f in CONTENT_FIELDS if f in fields]
            if edited:
                raw.append(Decision(id="", kind="feature_edited", at=at, by=by, feature_id=feature_id,
                                    text=self._edit_text(feature_id, edited, fields, row)))

        for acc in s.scalars(select(PrdAcceptanceRow).where(PrdAcceptanceRow.project_id == project_id)):
            prd = s.get(PrdRow, (project_id, acc.version))
            used = f" (features {', '.join(prd.feature_ids)})" if prd and prd.feature_ids else ""
            raw.append(Decision(id="", kind="prd_accepted", at=as_utc(acc.accepted_at), by=acc.accepted_by,
                                prd_version=acc.version, text=f"PRD version {acc.version} was accepted{used}."))

        for acc in s.scalars(select(DesignAcceptanceRow).where(DesignAcceptanceRow.project_id == project_id)):
            raw.append(Decision(id="", kind="design_accepted", at=as_utc(acc.accepted_at), by=acc.accepted_by,
                                design_version=acc.version, text=f"Design version {acc.version} was accepted."))

        raw += self._selection_events(s, project_id)
        raw += self._spec_events(s, project_id)
        raw.sort(key=lambda d: d.at)
        events = [d.model_copy(update={"id": f"D-{n}"}) for n, d in enumerate(raw, start=1)]

        # A rejection holds only while the feature is still rejected, and only the latest one for it.
        latest_rejection: dict[str, str] = {}
        for d in events:
            if d.kind == "feature_rejected":
                latest_rejection[d.feature_id] = d.id
        for d in events:
            if d.kind == "feature_rejected":
                row = features.get(d.feature_id)
                d.in_force = bool(row and row.status == "rejected" and latest_rejection[d.feature_id] == d.id)

        # Only the newest selection holds, and only while its problem list is the current one.
        newest = max((d for d in events if d.kind == "problems_selected"), key=lambda d: d.at, default=None)
        current_list = s.scalar(select(func.max(ProblemListRow.list_version)).where(ProblemListRow.project_id == project_id)) or 0
        for d in events:
            if d.kind == "problems_selected":
                d.in_force = d is newest and d.list_version == current_list
        return events

    @staticmethod
    def _selection_events(s, project_id: str) -> list[Decision]:
        """One decision per run of ticks. Ticking five boxes saves five times, and only the last one says what was chosen."""
        rows = list(s.scalars(select(ProblemSelectionRow).where(ProblemSelectionRow.project_id == project_id)
                              .order_by(ProblemSelectionRow.seq)))
        others = sorted(as_utc(r.changed_at) for r in s.scalars(select(FeatureHistoryRow).where(
            FeatureHistoryRow.project_id == project_id, FeatureHistoryRow.changed_by != "system"))) + sorted(
            as_utc(a.accepted_at) for a in s.scalars(select(PrdAcceptanceRow).where(PrdAcceptanceRow.project_id == project_id))
        ) + sorted(as_utc(a.accepted_at) for a in s.scalars(select(DesignAcceptanceRow).where(DesignAcceptanceRow.project_id == project_id))
        ) + sorted(as_utc(r.reviewed_at) for r in s.scalars(select(SpecReviewRow).where(SpecReviewRow.project_id == project_id))
        ) + sorted(as_utc(a.accepted_at) for a in s.scalars(select(SpecAcceptanceRow).where(SpecAcceptanceRow.project_id == project_id)))
        out: list[Decision] = []
        for n, r in enumerate(rows):
            at = as_utc(r.changed_at)
            nxt = rows[n + 1] if n + 1 < len(rows) else None
            # Skip a row if the next selection comes before any other decision: that later row replaces it.
            if nxt is not None and not any(at < o <= as_utc(nxt.changed_at) for o in others):
                continue
            titles = {p.id: p.data.get("title", p.id) for p in s.scalars(select(ProblemRow).where(
                ProblemRow.project_id == project_id, ProblemRow.list_version == r.list_version))}
            shown = "; ".join(f"{pid} {_quoted(titles.get(pid, pid))}" for pid in r.problem_ids[:5])
            more = f" and {len(r.problem_ids) - 5} more" if len(r.problem_ids) > 5 else ""
            text = (f"{len(r.problem_ids)} {'problem' if len(r.problem_ids) == 1 else 'problems'} selected for features: {shown}{more}."
                    if r.problem_ids else "The problem selection was cleared.")
            out.append(Decision(id="", kind="problems_selected", at=at, by=r.changed_by, problem_ids=list(r.problem_ids),
                                list_version=r.list_version, text=_one_line(text, 700)))
        return out

    @staticmethod
    def _spec_events(s, project_id: str) -> list[Decision]:
        """What a PM did to a spec (Session 33, ADR 0047), read from the review rows. Nothing is stored a second time.

        One decision per line the PM reviewed on its own. The defaults a PM accepted together are one decision per section
        (the same time, the same person), since a log of 40 identical lines says nothing a count doesn't. A line is "in force"
        while its newest review is the one that decided it: confirming a line and later rejecting it leaves the rejection.
        """
        rows = list(s.scalars(select(SpecReviewRow).where(SpecReviewRow.project_id == project_id).order_by(SpecReviewRow.seq)))
        newest = {(r.feature_id, r.version, r.ref): r.seq for r in rows}  # the last row per line wins
        out: list[Decision] = []
        bulk: dict[tuple, list[SpecReviewRow]] = {}
        for r in rows:
            where = f"{r.feature_id} spec version {r.version}"
            if r.bulk:
                bulk.setdefault((r.feature_id, r.version, r.section, as_utc(r.reviewed_at), r.reviewed_by), []).append(r)
                continue
            what = f'{where}, {r.section.replace("_", " ")}: the {r.weight} {_quoted(r.line_text)}'
            if r.action == "edited":
                text = f"{what} was edited. The PM changed it to {_quoted(r.text or '')}."
            elif r.action == "rejected":
                text = f"{what} was rejected." + (f" Reason: {_one_line(r.reason)}" if r.reason else "")
            else:
                text = f"{what} was confirmed."
            out.append(Decision(id="", kind=SPEC_LINE, at=as_utc(r.reviewed_at), by=r.reviewed_by, feature_id=r.feature_id,
                                spec_version=r.version, text=_one_line(text, 700), in_force=newest[(r.feature_id, r.version, r.ref)] == r.seq))
        for (feature_id, version, section, at, by), group in bulk.items():
            n = len(group)
            out.append(Decision(id="", kind="spec_defaults_accepted", at=at, by=by, feature_id=feature_id, spec_version=version,
                                text=f"{feature_id} spec version {version}: {n} {'default' if n == 1 else 'defaults'} in {section.replace('_', ' ')} "
                                     f"{'was' if n == 1 else 'were'} accepted together."))
        for acc in s.scalars(select(SpecAcceptanceRow).where(SpecAcceptanceRow.project_id == project_id)):
            out.append(Decision(id="", kind="spec_accepted", at=as_utc(acc.accepted_at), by=acc.accepted_by, feature_id=acc.feature_id,
                                spec_version=acc.version, text=f"{acc.feature_id} spec version {acc.version} was accepted."))
        return out

    @staticmethod
    def _edit_text(feature_id: str, edited: list[str], fields: dict, row: FeatureRow | None) -> str:
        parts = []
        if "title" in edited:
            parts.append(f"title changed from {_quoted(fields['title'].old_value)} to {_quoted(fields['title'].new_value)}")
        if "user_stories" in edited:
            parts.append(f"stories rewritten, now: {_story_gist(fields['user_stories'].new_value)}")
        if "acceptance_criteria" in edited:
            parts.append(f"acceptance criteria rewritten ({len(fields['acceptance_criteria'].new_value)} now)")
        if "effort" in edited:
            parts.append(f"Effort set to {fields['effort'].new_value:g} person-months")
        return _one_line(f"{feature_id} was edited by hand: " + "; ".join(parts) + ".", 700)

    # ---- the summary a model reads ----

    def past(self, project_id: str, limit: int = MAX_PAST_DECISIONS) -> PastDecisions | None:
        """The decisions that still hold, newest `limit` of them, with a rejected feature's problems named.

        None when there is nothing to tell the model, so a stage can leave the block out entirely.
        """
        with self.db.begin() as s:
            events = [d for d in self._events(s, project_id) if d.in_force and d.kind not in LOG_ONLY and d.kind != SPEC_LINE]
            shown = events[-limit:]
            for d in shown:
                if d.kind == "feature_rejected":
                    d.text += self._problem_titles(s, project_id, d.feature_id)
        return PastDecisions(items=shown) if shown else None

    def past_for_spec(self, project_id: str, feature_id: str, limit: int = MAX_PAST_SPEC_DECISIONS) -> PastDecisions | None:
        """What the PM decided about this feature's earlier specs: the lines still decided, newest `limit` of them. None when there are none.

        This is how project memory reaches the spec writer (ADR 0047). It sees confirmations, edits and rejections, and not
        the defaults accepted together: those say nothing a writer needs to keep to.
        """
        with self.db.begin() as s:
            events = [d for d in self._events(s, project_id) if d.kind == SPEC_LINE and d.feature_id == feature_id and d.in_force]
        shown = events[-limit:]
        return PastDecisions(items=shown) if shown else None

    @staticmethod
    def _problem_titles(s, project_id: str, feature_id: str) -> str:
        """What the rejected feature was about, in the problem list's own words. A feature's title alone can be too vague to match."""
        row = s.get(FeatureRow, (project_id, feature_id))
        if row is None:
            return ""
        titles = []
        for pid in row.data.get("problem_ids", []):
            problem = s.get(ProblemRow, (project_id, row.list_version, pid))
            if problem is not None:
                titles.append(_quoted(problem.data.get("title", pid)))
        return f" It addressed the problem(s): {'; '.join(titles)}." if titles else ""

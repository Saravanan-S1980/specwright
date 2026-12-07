"""The traceability chain: a tag on a prototype element, back to the story, the criterion and the evidence. Session 27, ADR 0040.

    button in the prototype  data-story="FT-1.S1"  data-ac="FT-1.AC1"
                                   │                      │
                                   ▼                      ▼
                       the story's text          the criterion's Given/When/Then
                                   │
                                   ▼
                  the evidence IDs the PRD scope saved on that story  ──►  the web app opens each one (the evidence panel)

The tags are IDs made in code (ADR 0031), so this is a lookup and no model is involved.

One thing to know: in Specwright a criterion belongs to a FEATURE, and only stories carry evidence (`UserStory.evidence_ids`).
So a criterion has no citations of its own. When an element is tagged with a criterion and no story, the evidence shown is the
evidence of that feature's stories, and the answer says so (`evidence_note`), instead of pretending the criterion cites it.
"""

from pydantic import BaseModel, Field

from app.designs import DesignRecord
from app.stages.prd import ScopeItem


class TraceStory(BaseModel):
    id: str
    feature_id: str
    feature_title: str = ""
    text: str
    evidence_ids: list[str]
    assumption: str | None = None


class TraceCriterion(BaseModel):
    id: str
    feature_id: str
    feature_title: str = ""
    given: str
    when: str
    then: str
    surface: str


class Trace(BaseModel):
    design_version: int
    stories: list[TraceStory] = Field(default_factory=list)
    criteria: list[TraceCriterion] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)  # every item behind the tag, once each, in the order they are cited
    evidence_note: str = ""  # says whose evidence this is when the tag has no story
    unknown: list[str] = Field(default_factory=list)  # IDs that are not in this design (a stale prototype, or a made-up tag)


def build_trace(design: DesignRecord, scope: list[ScopeItem], story_ids: list[str], criterion_ids: list[str]) -> Trace:
    """What stands behind the story and criterion IDs on one element. IDs not in the design are listed under `unknown`."""
    items = {i.feature_id: i for i in scope}
    spec_stories = {s.id: s for s in design.spec.stories}
    spec_criteria = {c.id: c for c in design.spec.criteria}
    trace = Trace(design_version=design.version)

    for sid in dict.fromkeys(story_ids):
        ref = spec_stories.get(sid)
        item = items.get(ref.feature_id) if ref else None
        if ref is None or item is None or not 1 <= ref.number <= len(item.user_stories):
            trace.unknown.append(sid)
            continue
        story = item.user_stories[ref.number - 1]
        trace.stories.append(TraceStory(id=sid, feature_id=item.feature_id, feature_title=item.title, text=ref.text,
                                        evidence_ids=list(story.evidence_ids), assumption=story.assumption))
    for cid in dict.fromkeys(criterion_ids):
        ref = spec_criteria.get(cid)
        if ref is None:
            trace.unknown.append(cid)
            continue
        item = items.get(ref.feature_id)
        trace.criteria.append(TraceCriterion(id=cid, feature_id=ref.feature_id, feature_title=item.title if item else "",
                                             given=ref.given, when=ref.when, then=ref.then, surface=ref.surface))

    cited = [e for s in trace.stories for e in s.evidence_ids]
    if not trace.stories and trace.criteria:
        # No story on the element: fall back to the stories of each criterion's feature, and say so.
        for feature_id in dict.fromkeys(c.feature_id for c in trace.criteria):
            item = items.get(feature_id)
            if item:
                cited += [e for s in item.user_stories for e in s.evidence_ids]
        trace.evidence_note = ("A criterion belongs to a feature and carries no citations of its own. "
                               "This is the evidence behind the stories of the feature it belongs to.")
    trace.evidence_ids = list(dict.fromkeys(cited))
    return trace


# ---- the script the Prototype tab's iframe loads --------------------------------------------------------------------
# The prototype is shown in a sandboxed iframe (`sandbox="allow-scripts"`, no `allow-same-origin`), so the web app cannot reach
# into it: the browser treats it as a stranger. The one way out is a message the page sends to its parent. This tiny script,
# added to index.html when the API serves it (the agent never writes it, a rebuild never loses it), sends one on every click
# on a tagged element. It reads attributes and posts text. It changes nothing and calls no URL.

TRACER_NAME = "__specwright_trace.js"
TRACER_JS = """\
// Added by Specwright when it serves a prototype. On a click on a tagged element, tell the page around the iframe which tag it was.
document.addEventListener("click", function (event) {
  var start = event.target && event.target.closest ? event.target : null;
  var el = start && start.closest("[data-story],[data-ac],[data-step]");
  if (!el) return;
  var words = function (name) { return (el.getAttribute(name) || "").split(/[\\s,]+/).filter(Boolean); };
  var screen = el.closest("[data-screen]");
  window.parent.postMessage({
    from: "specwright-prototype",
    screen: (el.getAttribute("data-screen") || (screen && screen.getAttribute("data-screen")) || ""),
    step: el.getAttribute("data-step") || "",
    stories: words("data-story"),
    criteria: words("data-ac"),
    label: (el.textContent || "").replace(/\\s+/g, " ").trim().slice(0, 80)
  }, "*");
}, true);
"""


def with_tracer(index_html: str) -> str:
    """index.html with the tracer script added. Added once, before the page's own scripts run."""
    tag = f'<script src="{TRACER_NAME}"></script>'
    if TRACER_NAME in index_html:
        return index_html
    if "</head>" in index_html:
        return index_html.replace("</head>", f"  {tag}\n</head>", 1)
    return tag + index_html

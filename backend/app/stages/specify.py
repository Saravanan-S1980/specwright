"""Stage 3b: specify. Turn one accepted feature into a spec a team could build from. It sits between Features and the PRD.

The PRD says why the features exist. It never says how a feature behaves: no rules, data, states, settings, edge cases
or integrations. No interview states those, so the PRD's rule "every sentence cites evidence" can't produce them.
This stage keeps the rule and adds a second kind of line (ADR 0045):

- `evidence`: the cited items show it. It must cite real IDs, and the citation checker reads it against them.
- `proposed`: the model's own design decision. No citations, a one-line rationale, and a PM confirms or changes it.

Claude writes what needs judgment. Our code does everything with one right answer (ADR 0004 again):
- the acceptance criteria are COPIED from the accepted feature, word for word. The model never writes them,
- the Mermaid flowchart text is rendered from nodes and edges the model returns, so it can't be malformed,
- the checks: sections present, basis labels well formed, citations exist, flowchart valid, criteria unchanged.
  None of them calls a model.

Then the same citation checker the PRD uses (agents/citation_checker.py) reads every `evidence` line against its IDs.
An `evidence` line the checker doesn't support is the failure that matters: a decision dressed up as a finding.
"""

import json
import re
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path
from typing import Iterator, Literal

from pydantic import BaseModel, Field

from app.config import settings
from app.llm import StructuredOutputError, call_structured
from app.schemas import AcceptanceCriterion, Evidence
from app.stages.define import Feature, format_items
from app.stages.design import _label  # makes text safe inside a Mermaid label
from app.stages.prd import CheckResult, Ref, Sentence, allowed_evidence_ids
from app.store import StoredProblem

PROMPT_DIR = Path(__file__).parent.parent / "prompts"

# The six sections, in the order of the document.
SECTIONS = ["problem_statement", "scope", "solution_overview", "solution_details", "evals", "open_items"]
TITLES = {
    "problem_statement": "Problem statement", "scope": "Scope boundary", "solution_overview": "Solution overview",
    "solution_details": "Solution details", "evals": "Evals", "open_items": "Open items and dependencies",
}


def available_prompts() -> list[str]:
    return sorted(p.stem for p in PROMPT_DIR.glob("specify_v*.md"))


def load_prompt(version: str | None = None) -> str:
    version = version or settings.specify_prompt
    if version not in available_prompts():  # only files we ship, so no "../../x"
        raise ValueError(f"Unknown prompt {version!r}. Choose from {available_prompts()}")
    return (PROMPT_DIR / f"{version}.md").read_text(encoding="utf-8")


# ---- what Claude writes: lines with a basis ----------------------------------

class Basis(BaseModel):
    """What a line rests on. Every item in the spec carries these three fields."""

    basis: Literal["evidence", "proposed"] = Field(
        description="evidence: cited items show it, so it MUST cite them. "
                    "proposed: your own design decision, so it cites nothing and gives a rationale")
    # No defaults on purpose. In strict mode a field with a default is optional, and the model then leaves it out:
    # the first live run came back with every evidence_ids and rationale empty (ADR 0045).
    evidence_ids: list[str] = Field(description="IDs of the items that show it. At least one for evidence. An empty list for proposed")
    rationale: str = Field(description="One line: why you propose this. Required for proposed. An empty string for evidence")

    def statement(self) -> str:
        """The line as one sentence. The citation checker reads this against the cited items."""
        raise NotImplementedError


class Line(Basis):
    text: str = Field(min_length=1, description="One statement. Never put evidence IDs in the text")

    def statement(self) -> str:
        return self.text


class DataField(Basis):
    name: str = Field(min_length=1, description="The field, e.g. 'hold.expires_at'")
    access: Literal["read", "write", "read and write"]
    source: str = Field(min_length=1, description="Where the value comes from, or goes: a screen, a system, a person, a setting")

    def statement(self) -> str:
        verb = {"read": "reads", "write": "writes", "read and write": "reads and writes"}[self.access]
        return f"The feature {verb} {self.name}. Source: {self.source}"


class EvalCase(Basis):
    behaviour: str = Field(min_length=1, description="The model-driven behaviour under test")
    input: str = Field(min_length=1, description="What the model is given")
    expected: str = Field(min_length=1, description="What a correct answer holds")

    def statement(self) -> str:
        return f"{self.behaviour}. Given: {self.input} Expected: {self.expected}"


class Metric(BaseModel):
    name: str = Field(min_length=1, description="What is measured")
    baseline: Line | None = Field(
        description="basis evidence, with the current number from the cited items. null when no item gives one: never guess")
    target: Line = Field(description="basis proposed: the number the team aims for")


# ---- the flowchart: nodes and edges, drawn by code ---------------------------

class FlowNode(BaseModel):
    id: str = Field(description="Letters and digits only, starting with a letter, e.g. 'checkStock'. Not a Mermaid word like 'end'")
    label: str = Field(min_length=1, description="What happens here, under 10 words")
    kind: Literal["start", "step", "decision", "end"]


class FlowEdge(BaseModel):
    source: str = Field(description="ID of the node it leaves")
    target: str = Field(description="ID of the node it enters")
    label: str = Field(description="The condition on the way out of a decision, e.g. 'yes' or 'stock is zero'. Empty otherwise")


class FlowChart(Basis):
    """The process or logic flow. Its basis is `evidence` only when an item describes the process (an SOP step list, say)."""

    nodes: list[FlowNode]
    edges: list[FlowEdge]

    def statement(self) -> str:
        labels = {n.id: n.label for n in self.nodes}
        return "The flow is: " + "; ".join(
            f"{labels.get(e.source, e.source)} -> {labels.get(e.target, e.target)}" + (f" ({e.label})" if e.label else "")
            for e in self.edges)


# ---- the six sections --------------------------------------------------------

class ProblemStatement(BaseModel):
    as_is: list[Line] = Field(description="How the work is done today")
    challenges: list[Line] = Field(description="What goes wrong, and for whom")
    opportunity: list[Line] = Field(description="What gets better if the feature works")


class ScopeBoundary(BaseModel):
    in_scope: list[Line]
    out_of_scope: list[Line]


class SolutionOverview(BaseModel):
    description: list[Line] = Field(description="Two to four lines: what the feature does, in plain words")
    flow: FlowChart


class SolutionDetails(BaseModel):
    """Section 4. The model writes every part but the last: code copies the acceptance criteria from the feature."""

    business_rules: list[Line] = Field(description="Rules and logic: thresholds, orderings, who wins a tie")
    data: list[DataField] = Field(description="Fields read and written, and where each comes from")
    states_and_transitions: list[Line] = Field(description="Each state, and each move between states with what triggers it")
    configuration: list[Line] = Field(description="What an admin can change, and the default")
    exceptions: list[Line] = Field(description="Exceptions and edge cases, and what happens in each")
    integrations: list[Line] = Field(description="Other systems this one talks to, and what passes between them")
    permissions_and_audit: list[Line] = Field(description="Who may do what, and what is logged")
    reporting: list[Line] = Field(description="What the team can see afterwards")
    non_functional: list[Line] = Field(description="Volume, speed and availability the feature needs")


    acceptance_criteria: list[AcceptanceCriterion] = Field(default_factory=list, description="Copied by code from the accepted feature")


# The parts of section 4 the model writes, in order. Code adds `acceptance_criteria` after them.
DETAIL_PARTS = [name for name in SolutionDetails.model_fields if name != "acceptance_criteria"]


class SpecEvals(BaseModel):
    metrics: list[Metric]
    test_cases: list[EvalCase] = Field(
        default_factory=list,
        description="Only when the feature has model-driven behaviour (a model classifies, ranks, writes or extracts). Otherwise empty")


class OpenItems(BaseModel):
    open_items: list[Line] = Field(description="Decisions and facts nobody has given yet")
    dependencies: list[Line] = Field(description="What must exist or be true first: systems, teams, data")


# The parts of the spec that hold plain lines. The model tags each line with one of these.
Part = Literal[
    "as_is", "challenges", "opportunity", "in_scope", "out_of_scope", "description",
    "business_rules", "states_and_transitions", "configuration", "exceptions", "integrations",
    "permissions_and_audit", "reporting", "non_functional", "open_items", "dependencies"]


class DraftLine(Line):
    part: Part = Field(description="Which part of the spec this line belongs to")


class SpecDraft(BaseModel):
    """What Claude writes. Code adds the ID, the title and the acceptance criteria, and sorts `lines` into the six sections.

    The model gets one flat list of tagged lines, not six nested sections. The nested shape was refused by the API:
    its strict-mode grammar was too large (ADR 0045). Code puts the lines back into sections, so everything after
    this point (the checks, the checker, the Markdown) works on the nested `FeatureSpec`.
    """

    lines: list[DraftLine] = Field(description="Every plain line of the spec, each tagged with its part")
    data: list[DataField] = Field(description="The fields the feature reads and writes")
    flow: FlowChart
    metrics: list[Metric]
    test_cases: list[EvalCase] = Field(
        description="Only when the feature has model-driven behaviour (a model classifies, ranks, writes or extracts). Otherwise an empty list")


class FeatureSpec(BaseModel):
    feature_id: str
    title: str
    problem_statement: ProblemStatement
    scope: ScopeBoundary
    solution_overview: SolutionOverview
    solution_details: SolutionDetails
    evals: SpecEvals
    open_items: OpenItems
    # How it was made, so a saved spec can be traced to a prompt and a model.
    prompt: str = ""
    model: str = ""


# ---- walking a spec ----------------------------------------------------------

class SpecLine(BaseModel):
    """One item of the spec and where it sits: 'solution_details.business_rules.2'."""

    ref: str
    section: str
    item: Basis


def _numbered(path: str, section: str, items: list) -> Iterator[SpecLine]:
    for n, item in enumerate(items, start=1):
        yield SpecLine(ref=f"{path}.{n}", section=section, item=item)


def iter_lines(spec: FeatureSpec) -> Iterator[SpecLine]:
    """Every line the model wrote, in document order. 1-based. The acceptance criteria are code's, so they aren't here."""
    ps, sc, ov, sd, ev, oi = (spec.problem_statement, spec.scope, spec.solution_overview, spec.solution_details,
                              spec.evals, spec.open_items)
    for name in ("as_is", "challenges", "opportunity"):
        yield from _numbered(f"problem_statement.{name}", "problem_statement", getattr(ps, name))
    for name in ("in_scope", "out_of_scope"):
        yield from _numbered(f"scope.{name}", "scope", getattr(sc, name))
    yield from _numbered("solution_overview.description", "solution_overview", ov.description)
    yield SpecLine(ref="solution_overview.flow", section="solution_overview", item=ov.flow)
    for name in DETAIL_PARTS:
        yield from _numbered(f"solution_details.{name}", "solution_details", getattr(sd, name))
    for n, m in enumerate(ev.metrics, start=1):
        if m.baseline:
            yield SpecLine(ref=f"evals.metrics.{n}.baseline", section="evals", item=m.baseline)
        yield SpecLine(ref=f"evals.metrics.{n}.target", section="evals", item=m.target)
    yield from _numbered("evals.test_cases", "evals", ev.test_cases)
    for name in ("open_items", "dependencies"):
        yield from _numbered(f"open_items.{name}", "open_items", getattr(oi, name))


def evidence_refs(spec: FeatureSpec) -> list[Ref]:
    """The lines for the citation checker: every line that has a basis of `evidence` and cites something.

    They are handed over as `Ref`s of the PRD's kind, so the checker (agents/citation_checker.py) needs no change.
    `proposed` lines cite nothing, so there is nothing to read them against.
    """
    return [Ref(ref=f"{spec.feature_id}.{line.ref}", section=line.section,
                sentence=Sentence(text=line.item.statement(), kind="fact", evidence_ids=line.item.evidence_ids))
            for line in iter_lines(spec) if line.item.basis == "evidence" and line.item.evidence_ids]


def proposals(spec: FeatureSpec) -> list[SpecLine]:
    return [line for line in iter_lines(spec) if line.item.basis == "proposed"]


def cited_ids(spec: FeatureSpec) -> list[str]:
    return list(dict.fromkeys(i for line in iter_lines(spec) for i in line.item.evidence_ids))


# ---- the flowchart, drawn and read back by code ------------------------------

NODE_ID = re.compile(r"[A-Za-z][A-Za-z0-9]*")
# Words Mermaid reads as syntax. A node called `end` ends the chart early, a known trap.
RESERVED = {"end", "graph", "flowchart", "subgraph", "style", "class", "classdef", "click", "default", "linkstyle", "direction"}
SHAPES = {"start": ("([", "])"), "step": ("[", "]"), "decision": ("{", "}"), "end": ("([", "])")}


def render_flowchart(flow: FlowChart) -> str:
    """The flow as Mermaid text. Labels go through the same cleaner the design stage uses, so no quote or bracket breaks a line."""
    lines = ["flowchart TD"]
    for n in flow.nodes:
        open_, close = SHAPES[n.kind]
        lines.append(f'    {n.id}{open_}"{_label(n.label)}"{close}')
    for e in flow.edges:
        said = f'|"{_label(e.label)}"|' if e.label.strip() else ""
        lines.append(f"    {e.source} -->{said} {e.target}")
    return "\n".join(lines)


NODE_LINE = re.compile(r'^    (\w+)(\(\[|\[|\{)"(.*)"(\]\)|\]|\})$')
EDGE_LINE = re.compile(r'^    (\w+) -->(?:\|"(.*)"\|)? (\w+)$')


def parse_flowchart(text: str) -> tuple[list[str], list[tuple[str, str]]] | str:
    """Read back the text `render_flowchart` makes: (node IDs, (source, target) pairs), or a message saying which line is wrong."""
    lines = text.splitlines()
    if not lines or lines[0] != "flowchart TD":
        return "The first line must be 'flowchart TD'."
    nodes, edges = [], []
    for n, line in enumerate(lines[1:], start=2):
        if m := NODE_LINE.match(line):
            nodes.append(m.group(1))
        elif m := EDGE_LINE.match(line):
            edges.append((m.group(1), m.group(3)))
        else:
            return f"Line {n} is neither a node nor an edge: {line.strip()[:60]}"
    return nodes, edges


def flowchart_problems(flow: FlowChart) -> list[str]:
    """Everything wrong with the flow, one line each. Empty means it draws."""
    problems = []
    ids = [n.id for n in flow.nodes]
    for i in dict.fromkeys(ids):
        if not NODE_ID.fullmatch(i):
            problems.append(f"Node ID {i!r} must be letters and digits only, starting with a letter.")
        elif i.lower() in RESERVED:
            problems.append(f"Node ID {i!r} is a Mermaid word. Pick another.")
    problems += [f"Node ID {i} is used twice." for i in dict.fromkeys(ids) if ids.count(i) > 1]
    problems += [f"Node {n.id} has an empty label." for n in flow.nodes if not _label(n.label).strip()]
    if len(flow.nodes) < 2:
        problems.append("The flow needs at least two nodes.")
    if sum(n.kind == "start" for n in flow.nodes) != 1:
        problems.append("The flow needs exactly one start node.")
    if not any(n.kind == "end" for n in flow.nodes):
        problems.append("The flow needs at least one end node.")
    known = set(ids)
    for e in flow.edges:
        for end in (e.source, e.target):
            if end not in known:
                problems.append(f"An edge uses {end}, which is not a node.")
    if problems:  # the graph checks below assume the IDs are sound
        return problems
    out: dict[str, list[FlowEdge]] = {i: [] for i in ids}
    for e in flow.edges:
        out[e.source].append(e)
    for n in flow.nodes:
        if n.kind == "end" and out[n.id]:
            problems.append(f"End node {n.id} has an edge leaving it.")
        if n.kind != "end" and not out[n.id]:
            problems.append(f"Node {n.id} is a dead end: nothing leaves it and it is not an end node.")
        if n.kind == "decision" and (len(out[n.id]) < 2 or any(not e.label.strip() for e in out[n.id])):
            problems.append(f"Decision {n.id} needs at least two edges leaving it, each with a label.")
    start = next(n.id for n in flow.nodes if n.kind == "start")
    reached, todo = {start}, [start]
    while todo:
        for e in out[todo.pop()]:
            if e.target not in reached:
                reached.add(e.target)
                todo.append(e.target)
    problems += [f"Node {i} can't be reached from the start." for i in ids if i not in reached]
    if problems:
        return problems
    parsed = parse_flowchart(render_flowchart(flow))  # what we would show must read back as the same graph
    if isinstance(parsed, str):
        problems.append(parsed)
    elif parsed[0] != ids or parsed[1] != [(e.source, e.target) for e in flow.edges]:
        problems.append("The drawn chart doesn't read back as the same nodes and edges.")
    return problems


# ---- the brief Claude starts from --------------------------------------------

def build_brief(feature: Feature, problems: list[StoredProblem], items: list[Evidence]) -> str:
    """The user message: the accepted feature, the problems behind it, and the evidence the writer may cite."""
    shown = {
        "id": feature.id, "title": feature.title,
        "stories": [{"number": n, "story": s.story, "cites": s.evidence_ids, "assumption": s.assumption}
                    for n, s in enumerate(feature.user_stories, start=1)],
        "criteria": [{"number": n, "given": c.given, "when": c.when, "then": c.then}
                     for n, c in enumerate(feature.acceptance_criteria, start=1)],
        "edge_cases": feature.edge_cases, "out_of_scope": feature.out_of_scope,
    }
    parts = [f'<feature id="{escape(feature.id, quote=True)}">\n{escape(json.dumps(shown, indent=1, ensure_ascii=False), quote=False)}\n</feature>']
    for p in problems:
        body = {"title": p.problem.title, "description": p.problem.description,
                "persona": p.problem.persona, "severity": p.problem.severity.value}
        parts.append(f'<problem id="{escape(p.id, quote=True)}">\n'
                     f"{escape(json.dumps(body, indent=1, ensure_ascii=False), quote=False)}\n</problem>")
    parts.append("The evidence you may cite:\n\n" + format_items(items, mark_answers=True))
    return "\n\n".join(parts)


# ---- writing the spec --------------------------------------------------------

def assemble(draft: SpecDraft, feature: Feature, *, prompt: str = "", model: str = "") -> FeatureSpec:
    """The model's draft sorted into the six sections, plus the part code owns: the acceptance criteria.

    The criteria are copied from the accepted feature (deep copies), so the model can't reword them.
    """
    by_part: dict[str, list[Line]] = {}
    for dl in draft.lines:
        by_part.setdefault(dl.part, []).append(Line(**dl.model_dump(exclude={"part"})))

    def part(name: str) -> list[Line]:
        return by_part.get(name, [])

    return FeatureSpec(
        feature_id=feature.id, title=feature.title,
        problem_statement=ProblemStatement(as_is=part("as_is"), challenges=part("challenges"), opportunity=part("opportunity")),
        scope=ScopeBoundary(in_scope=part("in_scope"), out_of_scope=part("out_of_scope")),
        solution_overview=SolutionOverview(description=part("description"), flow=draft.flow),
        solution_details=SolutionDetails(
            data=draft.data, acceptance_criteria=[c.model_copy(deep=True) for c in feature.acceptance_criteria],
            **{name: part(name) for name in DETAIL_PARTS if name != "data"}),
        evals=SpecEvals(metrics=draft.metrics, test_cases=draft.test_cases),
        open_items=OpenItems(open_items=part("open_items"), dependencies=part("dependencies")),
        prompt=prompt, model=model)


def write_spec(
    feature: Feature, problems: list[StoredProblem], evidence_by_id: dict[str, Evidence], *,
    prompt_version: str | None = None, model: str | None = None,
) -> tuple[FeatureSpec, list[str]]:
    """Ask Sonnet for one feature's spec. Returns the spec and the evidence IDs the writer was allowed to cite.

    Raises StructuredOutputError if the model never returns a valid draft.
    """
    prompt_version = prompt_version or settings.specify_prompt
    model = model or settings.model_main
    allowed = allowed_evidence_ids([feature], {feature.id: problems}, evidence_by_id)
    items = [evidence_by_id[i] for i in allowed if i in evidence_by_id]
    draft = call_structured(model=model, system=load_prompt(prompt_version),
                            user=build_brief(feature, problems, items), output_model=SpecDraft)
    return assemble(draft, feature, prompt=prompt_version, model=model), allowed


def write_specs(
    features: list[Feature], problems: dict[str, list[StoredProblem]], evidence_by_id: dict[str, Evidence], *,
    prompt_version: str | None = None, model: str | None = None, workers: int | None = None,
) -> tuple[list[FeatureSpec], dict[str, list[str]], dict[str, str]]:
    """One spec per feature, written in parallel. Returns (specs, allowed IDs by feature, errors by feature ID).

    A feature whose model call never returned a valid draft gets an error and no spec: the others still come back.
    """
    def one(f: Feature):
        try:
            return f.id, write_spec(f, problems.get(f.id, []), evidence_by_id, prompt_version=prompt_version, model=model), None
        except StructuredOutputError as exc:
            return f.id, None, str(exc)

    with ThreadPoolExecutor(max_workers=max(1, workers or settings.critic_workers)) as pool:
        results = list(pool.map(one, features))  # map keeps the input order
    specs = [r[1][0] for r in results if r[1]]
    allowed = {r[0]: r[1][1] for r in results if r[1]}
    errors = {r[0]: r[2] for r in results if r[2]}
    return specs, allowed, errors


# ---- the code checks (no model) ----------------------------------------------

def missing_by_section(spec: FeatureSpec) -> dict[str, list[str]]:
    """For each section, the parts that are empty. A section with no entry is complete.

    A part with nothing to say still gets one line ("None, because ..."), so an empty list means the writer skipped it.
    `test_cases` may be empty: it is only for model-driven behaviour.
    """
    ps, sc, ov, sd, ev, oi = (spec.problem_statement, spec.scope, spec.solution_overview, spec.solution_details,
                              spec.evals, spec.open_items)
    wanted = {
        "problem_statement": {"as_is": ps.as_is, "challenges": ps.challenges, "opportunity": ps.opportunity},
        "scope": {"in_scope": sc.in_scope, "out_of_scope": sc.out_of_scope},
        "solution_overview": {"description": ov.description, "flow": ov.flow.nodes},
        "solution_details": {**{name: getattr(sd, name) for name in DETAIL_PARTS},
                             "acceptance_criteria": sd.acceptance_criteria},
        "evals": {"metrics": ev.metrics},
        "open_items": {"open_items": oi.open_items, "dependencies": oi.dependencies},
    }
    return {s: [part for part, items in parts.items() if not items] for s, parts in wanted.items()
            if any(not items for items in parts.values())}


def check_sections(spec: FeatureSpec) -> CheckResult:
    """All six sections are there and every part has something in it."""
    missing = missing_by_section(spec)
    problems = [f"{TITLES[s]}: {part} is empty." for s in SECTIONS for part in missing.get(s, [])]
    return CheckResult(name="sections_present", passed=not problems, problems=problems)


def check_basis(spec: FeatureSpec) -> CheckResult:
    """Every line is labelled the way the rules say. An `evidence` line cites, a `proposed` line gives a reason and cites nothing.

    A metric's baseline is an `evidence` line and its target is a `proposed` one: a target is a decision.
    """
    problems = []
    for line in iter_lines(spec):
        b = line.item
        if b.basis == "evidence" and not b.evidence_ids:
            problems.append(f"{line.ref}: an evidence line that cites nothing.")
        if b.basis == "proposed" and b.evidence_ids:
            problems.append(f"{line.ref}: a proposed line that cites evidence. Cite it as an evidence line, or drop the IDs.")
        if b.basis == "proposed" and not b.rationale.strip():
            problems.append(f"{line.ref}: a proposed line with no rationale.")
        if line.ref.endswith(".baseline") and b.basis != "evidence":
            problems.append(f"{line.ref}: a baseline must be an evidence line. With no number in the evidence, leave it null.")
        if line.ref.endswith(".target") and b.basis != "proposed":
            problems.append(f"{line.ref}: a target must be a proposed line.")
    return CheckResult(name="basis_labelled", passed=not problems, problems=problems)


def check_citations(spec: FeatureSpec, evidence_by_id: dict[str, Evidence], allowed: list[str] | None = None) -> CheckResult:
    """Every cited ID exists and was one the writer was shown. (Whether the item supports the line is the checker agent's job.)"""
    problems = []
    for line in iter_lines(spec):
        for i in dict.fromkeys(line.item.evidence_ids):
            if i not in evidence_by_id:
                problems.append(f"{line.ref}: cites {i}, which is not in the project's evidence.")
            elif allowed is not None and i not in allowed:
                problems.append(f"{line.ref}: cites {i}, which the writer wasn't shown.")
    return CheckResult(name="citations_exist", passed=not problems, problems=problems)


def check_flowchart(spec: FeatureSpec) -> CheckResult:
    problems = flowchart_problems(spec.solution_overview.flow)
    return CheckResult(name="flowchart_parses", passed=not problems, problems=problems)


def check_criteria(spec: FeatureSpec, feature: Feature) -> CheckResult:
    """The acceptance criteria are exactly the accepted feature's: same ones, same words, same order."""
    if spec.solution_details.acceptance_criteria == feature.acceptance_criteria:
        return CheckResult(name="criteria_unchanged", passed=True)
    return CheckResult(name="criteria_unchanged", passed=False,
                       problems=[f"{feature.id}: the spec's acceptance criteria differ from the accepted feature's."])


def run_code_checks(spec: FeatureSpec, feature: Feature, evidence_by_id: dict[str, Evidence],
                    allowed: list[str] | None = None) -> list[CheckResult]:
    """All five code checks. No model, no network, same answer every time."""
    return [check_sections(spec), check_basis(spec), check_citations(spec, evidence_by_id, allowed),
            check_flowchart(spec), check_criteria(spec, feature)]


# ---- the Markdown file -------------------------------------------------------

def _mark(b: Basis) -> str:
    """What follows a line: an evidence line ends with its IDs, a proposal says it is one and why."""
    if b.basis == "evidence":
        return f"[{', '.join(dict.fromkeys(b.evidence_ids))}]"
    return f"**(Proposed.** *Why: {b.rationale.strip()}***)**"


def _line(b: Basis) -> str:
    return f"{b.statement()} {_mark(b)}"


def render_markdown(spec: FeatureSpec) -> str:
    """The spec as Markdown. Evidence lines carry their IDs; proposals are marked, with the reason, so a PM can confirm each."""
    out = [f"# {spec.feature_id}: {spec.title}", ""]

    def bullets(title: str | None, items: list[Basis]) -> None:
        if title:
            out.extend([f"**{title}**", ""])
        out.extend([f"- {_line(b)}" for b in items] + [""])

    ps, sc, ov, sd, ev, oi = (spec.problem_statement, spec.scope, spec.solution_overview, spec.solution_details,
                              spec.evals, spec.open_items)
    out.extend([f"## 1. {TITLES['problem_statement']}", ""])
    bullets("As-is", ps.as_is)
    bullets("Challenges", ps.challenges)
    bullets("Opportunity", ps.opportunity)
    out.extend([f"## 2. {TITLES['scope']}", ""])
    bullets("In scope", sc.in_scope)
    bullets("Out of scope", sc.out_of_scope)
    out.extend([f"## 3. {TITLES['solution_overview']}", ""])
    bullets(None, ov.description)
    out.extend([f"Flow {_mark(ov.flow)}", "", "```mermaid", render_flowchart(ov.flow), "```", ""])
    out.extend([f"## 4. {TITLES['solution_details']}", ""])
    for name in DETAIL_PARTS:
        bullets(name.replace("_", " ").capitalize(), getattr(sd, name))
    out.extend(["**Acceptance criteria** (copied from the accepted feature)", ""])
    out.extend([f"{n}. Given {c.given}, when {c.when}, then {c.then}" for n, c in enumerate(sd.acceptance_criteria, start=1)] + [""])
    out.extend([f"## 5. {TITLES['evals']}", ""])
    for m in ev.metrics:
        out.append(f"- **{m.name}.** Baseline: {_line(m.baseline) if m.baseline else 'No baseline in the evidence.'} Target: {_line(m.target)}")
    out.append("")
    if ev.test_cases:
        bullets("Test cases for the eval set", ev.test_cases)
    out.extend([f"## 6. {TITLES['open_items']}", ""])
    bullets("Open items", oi.open_items)
    bullets("Dependencies", oi.dependencies)
    return "\n".join(out)

"""Stage 2: synthesize. Turn a pile of Evidence into a ranked ProblemList.

Claude does the grouping, which needs judgment. Our code does everything that
must be exact: formatting the input safely, checking citations, and ranking.
See docs/decisions/0004-rank-and-check-citations-in-code.md.
"""

from html import escape
from pathlib import Path

from app.config import settings
from app.llm import call_structured
from app.schemas import Evidence, Problem, ProblemList, Severity

# Bump the version in the filename when the prompt changes, so eval results
# can say which prompt produced them. Old versions stay in place so an eval
# can compare them side by side (`run_evals.py --prompt`).
PROMPT_DIR = Path(__file__).parent.parent / "prompts"
# The default prompt is `settings.synthesize_prompt`, read at call time so
# callers never name a prompt unless they mean to override it.

# Higher number ranks first when two problems have the same frequency.
SEVERITY_RANK = {
    Severity.critical: 3,
    Severity.high: 2,
    Severity.medium: 1,
    Severity.low: 0,
}


def available_prompts() -> list[str]:
    return sorted(p.stem for p in PROMPT_DIR.glob("synthesize_v*.md"))


def load_prompt(version: str | None = None) -> str:
    version = version or settings.synthesize_prompt
    # Only names that match a file we ship are allowed, so a caller can't
    # sneak a path like "../../secret" into the file lookup.
    if version not in available_prompts():
        raise ValueError(f"Unknown prompt {version!r}. Choose from {available_prompts()}")
    return (PROMPT_DIR / f"{version}.md").read_text(encoding="utf-8")


# v1 and v2 talk about `<ticket>` tags. They stay frozen so old eval numbers
# stay reproducible, so they get the old tag. Everything newer gets `<evidence>`.
LEGACY_TICKET_PROMPTS = {"synthesize_v1", "synthesize_v2"}


def format_evidence(evidence: list[Evidence], legacy_tickets: bool = False) -> str:
    """Wrap each item in <evidence id="..." type="..." source="..."> tags.

    Why escape? An item could contain the text "</evidence>" and then write
    things that look like they sit outside it. Escaping turns < and > into
    &lt; and &gt;, so uploaded text can never close our tag. The id, type and
    source attributes are escaped too, because file names come from users.

    `legacy_tickets=True` writes the old `<ticket id="...">` form that the v1
    and v2 prompts describe.
    """
    blocks = []
    for item in evidence:
        text = escape(item.text)
        if item.title:
            text = f"Subject: {escape(item.title)}\n{text}"
        item_id = escape(item.id, quote=True)
        if legacy_tickets:
            blocks.append(f'<ticket id="{item_id}">\n{text}\n</ticket>')
            continue
        attrs = f'id="{item_id}" type="{item.source_type.value}"'
        source = item.metadata.get("source")
        if source:  # parsers put the file name here; tickets from a CSV have none
            attrs += f' source="{escape(source, quote=True)}"'
        blocks.append(f"<evidence {attrs}>\n{text}\n</evidence>")
    return "\n\n".join(blocks)


def clean_citations(problems: list[Problem], known_ids: set[str]) -> list[Problem]:
    """Drop evidence IDs Claude made up, and problems left with no evidence.

    Every output has to trace back to real evidence. A made-up ID would break
    that promise silently, so we remove it here instead of trusting the model.
    """
    cleaned = []
    for problem in problems:
        # dict.fromkeys removes duplicates and keeps the original order
        ids = [i for i in dict.fromkeys(problem.evidence_ids) if i in known_ids]
        if not ids:
            continue
        # Variants get the same treatment, and must stay inside the problem's
        # own IDs. A variant left with no evidence is dropped.
        variants = []
        for v in problem.variants:
            v_ids = [i for i in dict.fromkeys(v.evidence_ids) if i in ids]
            if v_ids:
                variants.append(v.model_copy(update={"evidence_ids": v_ids}))
        cleaned.append(problem.model_copy(update={"evidence_ids": ids, "variants": variants}))
    return cleaned


def rank(problems: list[Problem]) -> list[Problem]:
    """Most tickets first. Ties go to the more severe problem."""
    return sorted(
        problems,
        key=lambda p: (p.frequency, SEVERITY_RANK[p.severity]),
        reverse=True,
    )


def synthesize(
    evidence: list[Evidence],
    prompt_version: str | None = None,
    model: str | None = None,
) -> ProblemList:
    """Find the user problems in `evidence` and return them ranked.

    `prompt_version` defaults to `settings.synthesize_prompt` and `model` to the
    main model. Evals pass others to compare them.
    """
    prompt_version = prompt_version or settings.synthesize_prompt
    if not evidence:
        return ProblemList(problems=[])

    result = call_structured(
        model=model or settings.model_main,
        system=load_prompt(prompt_version),
        user=format_evidence(evidence, legacy_tickets=prompt_version in LEGACY_TICKET_PROMPTS),
        output_model=ProblemList,
    )
    known_ids = {item.id for item in evidence}
    return ProblemList(problems=rank(clean_citations(result.problems, known_ids)))

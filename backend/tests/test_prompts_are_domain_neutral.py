"""Guard: the prompts the product runs hold no single-domain words (Session 25, ADR 0035).

Specwright is a general tool. CareSlot (a clinic app) and Ledgerly (an expense app) are only demo
datasets. A clinic example inside a prompt pulls the model toward clinics, so this test fails if
one slips back in.

What it checks: the prompt each stage uses by default, read from `config.settings` (every setting
ending in `_prompt`) plus the classifier. Old prompt versions stay frozen so their eval numbers
stay reproducible, so they are not checked. Eval judges are not product prompts and take the domain
as input instead (see test_judge_prompts_take_the_domain_as_input). Tests and datasets are not
checked either: that is where the demo domains belong.
"""

import re
from pathlib import Path

from app.config import settings
from app.stages import classify

PROMPTS = Path(__file__).resolve().parent.parent / "app" / "prompts"

# Small on purpose. A word here means "this prompt is about one product". Add to it if another
# demo domain leaks in. The \w* catches plurals ("patients", "appointments").
DENYLIST = ("careslot", "clinic", "patient", "appointment", "doctor")
PATTERN = re.compile(r"\b(" + "|".join(DENYLIST) + r")\w*", re.IGNORECASE)


def banned_words(text: str) -> list[str]:
    """Every denylisted word in the text, lowercased, in order."""
    return [m.group(0).lower() for m in PATTERN.finditer(text)]


def product_prompt_names() -> list[str]:
    """The prompt files the product runs by default: one per `*_prompt` setting, plus the classifier."""
    names = {getattr(settings, field) for field in type(settings).__dataclass_fields__ if field.endswith("_prompt")}
    names.add(classify.PROMPT_VERSION)
    return sorted(names)


def test_the_scanner_catches_each_banned_word_and_its_plurals():
    assert banned_words("A Patient books an appointment with the doctor at the Clinic via CareSlot.") == [
        "patient", "appointment", "doctor", "clinic", "careslot"]
    assert banned_words("Clinics, patients, appointments and doctors.") == ["clinics", "patients", "appointments", "doctors"]
    assert banned_words("A customer files a claim for an order.") == []


def test_the_list_of_product_prompts_is_what_the_stages_use():
    names = product_prompt_names()
    # One name from each family, so a renamed setting can't silently shrink the list to nothing.
    for family in ("synthesize", "define", "prd", "prd_fix", "citation_checker", "design", "design_surface", "design_critic",
                   "contextualize", "classify", "critic", "feature_critic", "specify"):
        assert any(re.fullmatch(rf"{family}_v\d+", n) for n in names), f"no default prompt found for {family}"
    for name in names:
        assert (PROMPTS / f"{name}.md").exists(), f"{name}.md is a default but the file is missing"


def test_no_product_prompt_names_a_demo_domain():
    problems = {}
    for name in product_prompt_names():
        found = banned_words((PROMPTS / f"{name}.md").read_text(encoding="utf-8"))
        if found:
            problems[name] = sorted(set(found))
    assert not problems, (
        f"These prompts name a single domain: {problems}. Use a neutral example, or rotate examples "
        "across unrelated domains, and make a new prompt version (old versions stay frozen).")


def test_judge_prompts_take_the_domain_as_input():
    """The current eval judges hold no product of their own: they read a <dataset> line."""
    for name in ("define_judge_v2", "prd_judge_v3", "relevance_judge_v3"):
        text = (PROMPTS / f"{name}.md").read_text(encoding="utf-8")
        assert "`<dataset>`" in text, f"{name} doesn't tell the judge where the product is described"
        assert not banned_words(text), f"{name} still names a demo domain: {sorted(set(banned_words(text)))}"
        assert "health clinic" not in text.lower()

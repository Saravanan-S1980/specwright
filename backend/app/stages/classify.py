"""Stage 0: decide what kind of document an uploaded file is.

Users won't label their files. A cheap, fast model can, and this is the first
stage routed to Haiku (see docs/decisions/0006-model-routing.md). The answer is
a label from a fixed list, so a wrong answer is easy to measure with an eval.
"""

from html import escape
from pathlib import Path

from pydantic import BaseModel, Field

from app.config import settings
from app.ingest.preview import HEAD_CHARS
from app.llm import call_structured
from app.schemas import SourceType

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "classify_v2.md"
PROMPT_VERSION = "classify_v2"


class Classification(BaseModel):
    source_type: SourceType
    reason: str = Field(description="One short sentence naming the clues that decided it")


def format_file(filename: str, head: str) -> str:
    # Escape for the same reason as in synthesize: a file that contains "</file>"
    # must not be able to close our tag and write text that looks like ours.
    return f'<file name="{escape(filename, quote=True)}">\n{escape(head[:HEAD_CHARS])}\n</file>'


def classify(filename: str, head: str, model: str | None = None) -> Classification:
    """Label one file from its name and first 2,000 characters."""
    return call_structured(
        model=model or settings.model_fast,
        system=PROMPT_PATH.read_text(encoding="utf-8"),
        user=format_file(filename, head),
        output_model=Classification,
    )

"""The only module that calls the Anthropic API.

Every pipeline stage goes through `call_structured`. Keeping the API in one
place means one spot for retries, tracing and (later) cost tracking.

How we get structured output with tool use:
1. We describe one "tool" whose input_schema is the Pydantic model's JSON schema.
2. We tell Claude to answer by calling that tool. Claude then writes its answer
   as the tool's arguments, which is JSON shaped like our schema.
3. We never run the tool. We just read its arguments and validate them with
   Pydantic. If they don't fit, we retry once.

Why not force the tool with tool_choice={"type": "tool"}? Our main and deep
models (Sonnet 5.5, Opus 5.5) reject forced tool choice with a 400. We use
tool_choice "auto" plus strict mode and a clear instruction instead.
See docs/decisions/0003-structured-output-via-tool-use.md.
"""

import copy
import json
import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypeVar

from anthropic import Anthropic
from pydantic import BaseModel, ValidationError

from app.config import cost_usd, settings

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

# Where every call gets logged, one JSON object per line. traces/ is gitignored.
TRACE_PATH = Path("traces/calls.jsonl")

# One retry is enough to fix most slips without hiding a broken prompt.
MAX_ATTEMPTS = 2

# Plenty of room for a ranked problem list. Too low and the JSON gets cut off.
MAX_TOKENS = 16000

# Strict mode can't enforce these keywords, so we drop them from the schema we
# send. Pydantic still checks them when it validates the answer.
_UNSUPPORTED_KEYWORDS = {
    "minLength", "maxLength", "minimum", "maximum", "exclusiveMinimum",
    "exclusiveMaximum", "multipleOf", "minItems", "maxItems", "pattern",
}


class StructuredOutputError(Exception):
    """Claude didn't return valid data after every attempt."""


def _get_client() -> Anthropic:
    # Pass the key explicitly. Cloud sessions don't expose ANTHROPIC_API_KEY,
    # so the SDK's default lookup would fail there (see ADR 0002).
    return Anthropic(api_key=settings.api_key)


def tool_schema(output_model: type[BaseModel]) -> dict[str, Any]:
    """Turn a Pydantic model into a JSON schema that strict tool use accepts."""
    schema = copy.deepcopy(output_model.model_json_schema())

    def clean(node: Any) -> None:
        if isinstance(node, dict):
            for key in _UNSUPPORTED_KEYWORDS & node.keys():
                del node[key]
            # Strict mode needs every object to forbid extra keys.
            if node.get("type") == "object":
                node["additionalProperties"] = False
            for value in node.values():
                clean(value)
        elif isinstance(node, list):
            for item in node:
                clean(item)

    clean(schema)
    return schema


def _tool_name(output_model: type[BaseModel]) -> str:
    # e.g. ProblemList -> "submit_problemlist". Tool names must be simple.
    return f"submit_{output_model.__name__.lower()}"


def write_trace(record: dict[str, Any], path: Path | None = None) -> None:
    """Append one JSON line to the trace file (`traces/calls.jsonl` unless `path` says otherwise)."""
    # A trace failure should never break the pipeline, so we only log it.
    # TRACE_PATH is read here, not in the signature, so tests can point it elsewhere.
    path = path or TRACE_PATH
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
    except OSError as exc:
        logger.warning("could not write trace: %s", exc)


def call_structured(model: str, system: str, user: str | list[dict[str, Any]], output_model: type[T]) -> T:
    """Ask Claude for data shaped like `output_model` and return it validated.

    `user` is text, or a list of content blocks when the question includes an image (the vision check sends a screenshot).

    Retries once if Claude skips the tool or returns data Pydantic rejects.
    Raises StructuredOutputError if both attempts fail.
    """
    client = _get_client()
    name = _tool_name(output_model)
    tool = {
        "name": name,
        "description": f"Submit your final answer as a {output_model.__name__}.",
        "input_schema": tool_schema(output_model),
        "strict": True,  # the API checks the arguments match the schema
    }
    # The instruction does the job a forced tool_choice used to do.
    full_system = f"{system}\n\nAlways answer by calling the {name} tool exactly once."
    messages: list[dict[str, Any]] = [{"role": "user", "content": user}]

    last_error = ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        start = time.perf_counter()
        response = client.messages.create(
            model=model,
            max_tokens=MAX_TOKENS,
            system=full_system,
            messages=messages,
            tools=[tool],
            tool_choice={"type": "auto"},
        )
        latency_ms = round((time.perf_counter() - start) * 1000)

        write_trace({
            "ts": time.time(),
            "model": model,
            "output_model": output_model.__name__,
            "attempt": attempt,
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
            "cost_usd": round(
                cost_usd(model, response.usage.input_tokens, response.usage.output_tokens), 6
            ),
            "latency_ms": latency_ms,
            "stop_reason": response.stop_reason,
        })

        tool_use = next(
            (b for b in response.content if b.type == "tool_use" and b.name == name), None
        )
        if tool_use is None:
            last_error = f"no {name} call (stop_reason={response.stop_reason})"
            feedback = f"You didn't call the {name} tool. Call it now with your answer."
        else:
            try:
                return output_model.model_validate(tool_use.input)
            except ValidationError as exc:
                last_error = str(exc)
                feedback = f"Your {name} input failed validation:\n{exc}\nCall it again, fixed."

        logger.warning("attempt %d failed: %s", attempt, last_error)
        # Show Claude its own answer plus what was wrong, so the retry can fix it.
        messages.append({"role": "assistant", "content": response.content})
        if tool_use is not None:
            # A tool_use block must be answered by a tool_result block.
            messages.append({"role": "user", "content": [{
                "type": "tool_result",
                "tool_use_id": tool_use.id,
                "content": feedback,
                "is_error": True,
            }]})
        else:
            messages.append({"role": "user", "content": feedback})

    raise StructuredOutputError(f"no valid {output_model.__name__} after "
                                f"{MAX_ATTEMPTS} attempts: {last_error}")


@dataclass
class TextResult:
    """A plain-text answer plus what the call used, split the way the API bills it."""

    text: str
    input_tokens: int  # uncached input, full price
    output_tokens: int
    cache_read_tokens: int  # served from the cache: 10% of the input price
    cache_write_tokens: int  # written to the cache: 125% of the input price

    def cost(self, model: str) -> float:
        return cost_usd(model, self.input_tokens, self.output_tokens,
                        self.cache_read_tokens, self.cache_write_tokens)


def call_text_with_document(model: str, system: str, document: str, question: str,
                            max_tokens: int = 300) -> TextResult:
    """Ask a short free-text question about a long document, caching the document.

    Prompt caching in one paragraph: the API remembers the start of a prompt for
    about five minutes. If the next request begins with exactly the same text,
    that part is read from the cache at 10% of the normal price instead of being
    processed again. So the document goes first, marked with `cache_control`,
    and only `question` changes between calls. System prompt and document are
    both before the marker, so both are cached. See ADR 0019.

    Used by the contextual chunking step: one call per chunk, same document.
    """
    client = _get_client()
    start = time.perf_counter()
    response = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=system,
        # Thinking off and effort low: this is a one-sentence label, not a puzzle.
        thinking={"type": "disabled"},
        output_config={"effort": "low"},
        messages=[{"role": "user", "content": [
            {"type": "text", "text": document, "cache_control": {"type": "ephemeral"}},
            {"type": "text", "text": question},
        ]}],
    )
    latency_ms = round((time.perf_counter() - start) * 1000)
    usage = response.usage
    result = TextResult(
        text="".join(b.text for b in response.content if b.type == "text").strip(),
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        # The cache fields are None on responses that don't use caching.
        cache_read_tokens=getattr(usage, "cache_read_input_tokens", 0) or 0,
        cache_write_tokens=getattr(usage, "cache_creation_input_tokens", 0) or 0,
    )
    write_trace({
        "ts": time.time(),
        "model": model,
        "output_model": "text",
        "attempt": 1,
        "input_tokens": result.input_tokens,
        "output_tokens": result.output_tokens,
        "cache_read_tokens": result.cache_read_tokens,
        "cache_write_tokens": result.cache_write_tokens,
        "cost_usd": round(result.cost(model), 6),
        "latency_ms": latency_ms,
        "stop_reason": response.stop_reason,
    })
    return result


@dataclass
class ToolTurn:
    """One model turn in an agent loop: what Claude said, which tools it asked for, what it cost."""

    content: list[Any]  # the raw blocks. The loop appends these to the history unchanged.
    stop_reason: str | None
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int
    cache_write_tokens: int
    latency_ms: int

    @property
    def tool_calls(self) -> list[Any]:
        return [b for b in self.content if b.type == "tool_use"]

    @property
    def text(self) -> str:
        return "".join(b.text for b in self.content if b.type == "text").strip()

    def cost(self, model: str) -> float:
        return cost_usd(model, self.input_tokens, self.output_tokens,
                        self.cache_read_tokens, self.cache_write_tokens)


def call_with_tools(model: str, system: str, messages: list[dict[str, Any]],
                    tools: list[dict[str, Any]], effort: str = "medium",
                    max_tokens: int = 8000) -> ToolTurn:
    """One turn of a tool-use loop. The caller owns the loop, the history and the tools.

    `call_structured` uses one tool as an answer form. Here Claude picks among
    several tools, our code runs the one it chose, and we call this again with
    the result appended to `messages`. Claude decides when to stop.

    tool_choice stays "auto": Sonnet 5.5 and Opus 5.5 reject a forced tool (ADR 0003).
    Thinking is left on its default (adaptive). Opus 5.5 can't turn it off, so
    `effort` is the only dial. The thinking blocks are in `content`, and the loop
    sends them back untouched, which the API requires.
    """
    client = _get_client()
    start = time.perf_counter()
    response = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=system,
        messages=messages,
        tools=tools,
        tool_choice={"type": "auto"},
        output_config={"effort": effort},
    )
    latency_ms = round((time.perf_counter() - start) * 1000)
    usage = response.usage
    turn = ToolTurn(
        content=list(response.content),
        stop_reason=response.stop_reason,
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        cache_read_tokens=getattr(usage, "cache_read_input_tokens", 0) or 0,
        cache_write_tokens=getattr(usage, "cache_creation_input_tokens", 0) or 0,
        latency_ms=latency_ms,
    )
    write_trace({
        "ts": time.time(),
        "model": model,
        "output_model": "tool_turn",
        "attempt": 1,
        "input_tokens": turn.input_tokens,
        "output_tokens": turn.output_tokens,
        "cache_read_tokens": turn.cache_read_tokens,
        "cache_write_tokens": turn.cache_write_tokens,
        "cost_usd": round(turn.cost(model), 6),
        "latency_ms": latency_ms,
        "stop_reason": turn.stop_reason,
    })
    return turn

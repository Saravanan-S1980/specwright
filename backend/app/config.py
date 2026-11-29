"""Settings and model IDs. The only place model names live.

Model and prompt choices live here and nowhere else.
Model routing: cheap fast model for parsing and tagging, main model for
synthesis and specs, deep model for critique. Override any of them with
environment variables without touching code.
"""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    model_fast: str = os.getenv("SPECWRIGHT_MODEL_FAST", "claude-haiku-5-5")
    model_main: str = os.getenv("SPECWRIGHT_MODEL_MAIN", "claude-sonnet-5-5")
    model_deep: str = os.getenv("SPECWRIGHT_MODEL_DEEP", "claude-opus-5-5")
    # Which synthesize prompt every entry point uses (API, MCP server, evals).
    # Prompt files are named synthesize_vN.md in app/prompts/.
    synthesize_prompt: str = os.getenv("SPECWRIGHT_SYNTHESIZE_PROMPT", "synthesize_v4")
    max_upload_bytes: int = 5 * 1024 * 1024  # 5 MB is plenty for a demo CSV
    # Why a custom name first? Claude Code cloud sessions don't pass
    # ANTHROPIC_API_KEY through (it's reserved for Claude Code's own auth),
    # so the app reads SPECWRIGHT_API_KEY and falls back to the standard name
    # for local runs. See docs/decisions/0002-api-key-variable.md.
    api_key: str | None = os.getenv("SPECWRIGHT_API_KEY") or os.getenv("ANTHROPIC_API_KEY")


# USD per million tokens, (input, output). Prices live here so cost tracking in
# llm.py and the evals read one table. Update it when Anthropic changes prices.
PRICES: dict[str, tuple[float, float]] = {
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-opus-5-5": (4.00, 20.00),
}


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    """Dollar cost of one call. An unknown model costs 0.0, so the table is easy to spot as stale."""
    price_in, price_out = PRICES.get(model, (0.0, 0.0))
    return input_tokens / 1e6 * price_in + output_tokens / 1e6 * price_out


settings = Settings()

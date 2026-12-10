"""Settings and model IDs. The only place model names live.

Model and prompt choices live here and nowhere else.
Model routing: cheap fast model for parsing and tagging, main model for
synthesis and specs, deep model for critique. Override any of them with
environment variables without touching code.
"""

import os
from dataclasses import dataclass
from pathlib import Path

# Default file paths are built from where this file lives, not from wherever you run from.
# Claude Desktop starts the MCP server from a folder we don't control, and the API and the
# MCP server should see the same projects and the same caches. (A relative cache path once made the
# server write to, and look for embeddings in, whatever folder it happened to start in.)
BACKEND_DIR = Path(__file__).resolve().parents[1]
DEFAULT_DATABASE_URL = f"sqlite:///{BACKEND_DIR / '.data' / 'specwright.db'}"
DEFAULT_EMBED_CACHE = str(BACKEND_DIR / ".cache" / "embeddings")
DEFAULT_CONTEXT_CACHE = str(BACKEND_DIR / ".cache" / "contexts")


def data_dir_from_env() -> Path | None:
    """The one folder that holds the database and both caches, or None to use the defaults above.

    The Claude Desktop extension sets SPECWRIGHT_DATA_DIR. Set the same variable for the API and the web app and
    they read what the extension wrote (Session 37, ADR 0051). A value that still looks like "${user_config...}"
    is a placeholder Claude Desktop never filled in, so it counts as not set.
    """
    raw = os.getenv("SPECWRIGHT_DATA_DIR", "").strip()
    if not raw or raw.startswith("${"):
        return None
    return Path(raw).expanduser().resolve()


DATA_DIR = data_dir_from_env()
# These three move together. The specific variables below (SPECWRIGHT_DATABASE_URL and the two cache settings) still win
# if someone sets them, so a setup that worked before keeps working.
DATA_DIR_DATABASE_URL = f"sqlite:///{DATA_DIR / 'specwright.db'}" if DATA_DIR else DEFAULT_DATABASE_URL
DATA_DIR_EMBED_CACHE = str(DATA_DIR / "cache" / "embeddings") if DATA_DIR else DEFAULT_EMBED_CACHE
DATA_DIR_CONTEXT_CACHE = str(DATA_DIR / "cache" / "contexts") if DATA_DIR else DEFAULT_CONTEXT_CACHE


@dataclass(frozen=True)
class Settings:
    model_fast: str = os.getenv("SPECWRIGHT_MODEL_FAST", "claude-haiku-5-5")
    model_main: str = os.getenv("SPECWRIGHT_MODEL_MAIN", "claude-sonnet-5-5")
    model_deep: str = os.getenv("SPECWRIGHT_MODEL_DEEP", "claude-opus-5-5")
    # Which synthesize prompt every entry point uses (API, MCP server, evals).
    # Prompt files are named synthesize_vN.md in app/prompts/.
    synthesize_prompt: str = os.getenv("SPECWRIGHT_SYNTHESIZE_PROMPT", "synthesize_v5")
    max_upload_bytes: int = 5 * 1024 * 1024  # 5 MB is plenty for a demo CSV
    # Where projects, evidence, problems and features are saved (Session 20, ADR 0026). SQLite is a
    # single file. To move to Postgres, set this to e.g. postgresql+psycopg://user:pw@host/db
    # and install the driver. No code changes: every table uses types both databases have.
    database_url: str = os.getenv("SPECWRIGHT_DATABASE_URL", DATA_DIR_DATABASE_URL)
    # Why a custom name first? Claude Code cloud sessions don't pass
    # ANTHROPIC_API_KEY through (it's reserved for Claude Code's own auth),
    # so the app reads SPECWRIGHT_API_KEY and falls back to the standard name
    # for local runs. See docs/decisions/0002-api-key-variable.md.
    api_key: str | None = os.getenv("SPECWRIGHT_API_KEY") or os.getenv("ANTHROPIC_API_KEY")

    # Retrieval (Voyage AI). The embedding model turns text into vectors; the
    # reranker re-scores a shortlist by reading query and item together.
    # See docs/decisions/0016-hybrid-retrieval.md for why these two.
    voyage_api_key: str | None = os.getenv("VOYAGE_API_KEY")
    embed_model: str = os.getenv("SPECWRIGHT_EMBED_MODEL", "voyage-4-lite")
    rerank_model: str = os.getenv("SPECWRIGHT_RERANK_MODEL", "rerank-2.5")
    # Embeddings are cached on disk so re-running an eval doesn't pay twice.
    # An absolute path inside backend/ (like the database), so it doesn't depend on where you run from. Gitignored.
    embed_cache_dir: str = os.getenv("SPECWRIGHT_EMBED_CACHE", DATA_DIR_EMBED_CACHE)
    # Contextual chunks (Session 15c): a one-off Haiku call per chunk. Cached on
    # disk too, so changing nothing means paying nothing. Gitignored with .cache/.
    context_cache_dir: str = os.getenv("SPECWRIGHT_CONTEXT_CACHE", DATA_DIR_CONTEXT_CACHE)
    context_prompt: str = os.getenv("SPECWRIGHT_CONTEXT_PROMPT", "contextualize_v2")
    # What the product searches with (Session 16). These are the winners from
    # Session 15c: contextual chunks, hybrid search, reranked. Plain strings so
    # this file doesn't import the retrieval package. Valid values are the
    # Chunking and Mode names in app/retrieval. "qa" skips the Haiku calls at
    # upload and costs about 8 points of capped precision@5 (0.768 against 0.850, ADR 0019).
    search_chunking: str = os.getenv("SPECWRIGHT_SEARCH_CHUNKING", "contextual")
    search_mode: str = os.getenv("SPECWRIGHT_SEARCH_MODE", "hybrid_rerank")
    # Cosine similarity at or above which a new item is flagged as a near-duplicate
    # of an existing one. Chosen from the clinic datasets, see ADR 0021.
    duplicate_threshold: float = float(os.getenv("SPECWRIGHT_DUPLICATE_THRESHOLD", "0.93"))

    # The critic agent (Session 18, ADR 0023). It runs on the deep model, per ADR 0006.
    # Prompt files are named critic_vN.md in app/prompts/.
    critic_prompt: str = os.getenv("SPECWRIGHT_CRITIC_PROMPT", "critic_v1")
    # A "step" is one model call. The last step may only call `verdict`.
    critic_max_steps: int = int(os.getenv("SPECWRIGHT_CRITIC_MAX_STEPS", "6"))
    # Hard stop for one critique run (every problem in the list), in US dollars.
    # Checked before each model call, so a run can overshoot by one step per worker.
    critic_max_cost_usd: float = float(os.getenv("SPECWRIGHT_CRITIC_MAX_COST", "4.00"))
    # Problems are reviewed in parallel. Each problem's loop is independent.
    critic_workers: int = int(os.getenv("SPECWRIGHT_CRITIC_WORKERS", "4"))
    # Opus 5.5 can't switch thinking off, so effort is the only dial. Its default is medium.
    critic_effort: str = os.getenv("SPECWRIGHT_CRITIC_EFFORT", "medium")

    # The define stage (Session 19, ADR 0024). It writes with the main model, per ADR 0006,
    # and the feature critic reviews with the deep model. Prompts are named define_vN.md
    # and feature_critic_vN.md in app/prompts/. v2 won the comparison with v1 (ADR 0025). v3 is v2 plus the
    # past-decisions section (Session 22, ADR 0029). v4 is v3 plus a `surface` on every criterion (Session 23, ADR 0032).
    define_prompt: str = os.getenv("SPECWRIGHT_DEFINE_PROMPT", "define_v5")
    feature_critic_prompt: str = os.getenv("SPECWRIGHT_FEATURE_CRITIC_PROMPT", "feature_critic_v1")
    # The most problems one define call accepts. Each costs a few cents on Opus and Sonnet.
    define_max_problems: int = int(os.getenv("SPECWRIGHT_DEFINE_MAX_PROBLEMS", "20"))

    # The PRD stage (Session 21, ADR 0027). Sonnet writes it, the citation checker (Opus, same loop
    # settings and cost cap as the critics above) reads every cited sentence against its evidence.
    # Prompts are named prd_vN.md and citation_checker_vN.md in app/prompts/.
    prd_prompt: str = os.getenv("SPECWRIGHT_PRD_PROMPT", "prd_v3")  # v2 = v1 + the past-decisions section (Session 22); v3 = neutral examples (Session 25)
    # The fix loop (Session 22, ADR 0028): flagged sentences go back to the writer, at most this many rounds.
    prd_fix_prompt: str = os.getenv("SPECWRIGHT_PRD_FIX_PROMPT", "prd_fix_v4")
    prd_fix_rounds: int = int(os.getenv("SPECWRIGHT_PRD_FIX_ROUNDS", "2"))
    # After the last round, a sentence that is still flagged gets one more pass (Session 25, ADR 0037): take the unsupported
    # clause out and list it under Choices to confirm, instead of keeping text the checker keeps rejecting.
    prd_fix_final_prompt: str = os.getenv("SPECWRIGHT_PRD_FIX_FINAL_PROMPT", "prd_fix_final_v1")
    citation_checker_prompt: str = os.getenv("SPECWRIGHT_CITATION_CHECKER_PROMPT", "citation_checker_v3")
    # Sentences one checker run reads. Smaller batches mean more parallel runs and more repeated reading.
    citation_batch_size: int = int(os.getenv("SPECWRIGHT_CITATION_BATCH_SIZE", "8"))

    # The specify stage (Session 32, ADR 0045). Sonnet writes one spec per accepted feature (specify_vN.md in app/prompts/). Every line is
    # `evidence` (cited, and the citation checker above reads it), `feature` (restates the accepted feature, cited by number) or
    # `proposed` (a decision for the PM to confirm). v2 adds the feature basis, the weights and the stricter rules for proposals. v3 (Session 33, ADR 0046) defines the weights by trade-off, and code sets the kinds it can know (question, check).
    specify_prompt: str = os.getenv("SPECWRIGHT_SPECIFY_PROMPT", "specify_v3")

    # The design stage (Session 23, ADR 0031 and 0032). Sonnet classifies any criterion that has no surface yet
    # (design_surface_vN.md), then writes the screens, message templates and behind-the-scenes notes once
    # (design_vN.md) and then each feature's flows (design_flows_vN.md). A failed code check, and each criterion
    # the design critic flags, goes back to the writer for up to `design_fix_rounds` rounds (design_fix_vN.md). The
    # design critic (Opus, same loop settings and cost cap as the critics above, one cap for every review in the loop)
    # reads each feature's screen and message criteria against its flows and templates (design_critic_vN.md). v2 of the three design prompts adds messages and surfaces to v1. design_v4 (Session 29, ADR 0043) adds `shown_in` to components.
    design_prompt: str = os.getenv("SPECWRIGHT_DESIGN_PROMPT", "design_v4")
    design_flows_prompt: str = os.getenv("SPECWRIGHT_DESIGN_FLOWS_PROMPT", "design_flows_v2")
    design_surface_prompt: str = os.getenv("SPECWRIGHT_DESIGN_SURFACE_PROMPT", "design_surface_v2")
    design_fix_prompt: str = os.getenv("SPECWRIGHT_DESIGN_FIX_PROMPT", "design_fix_v2")
    # A `shown_in` fault (a state name the screen doesn't have) is fixed by a call of its own with a tiny schema, because the main fix call's schema has no room for the field (ADR 0043).
    design_fix_shown_in_prompt: str = os.getenv("SPECWRIGHT_DESIGN_FIX_SHOWN_IN_PROMPT", "design_fix_shown_in_v1")
    design_fix_rounds: int = int(os.getenv("SPECWRIGHT_DESIGN_FIX_ROUNDS", "2"))
    design_critic_prompt: str = os.getenv("SPECWRIGHT_DESIGN_CRITIC_PROMPT", "design_critic_v3")

    # The prototype builder (Session 26, ADR 0038). It runs in the Claude Agent SDK harness, not in a loop we wrote:
    # Claude gets file tools and a shell limited to three npm commands, and works until the build passes or a limit below stops it.
    # The prompt file is named prototype_builder_vN.md in app/prompts/. Sonnet writes the code (model_main, ADR 0006). v2 (Session 28, ADR 0042) keeps every component in every state; v3 (Session 29, ADR 0043) draws a component with `shown_in` only in those states. v1 and v2 stay frozen.
    prototype_prompt: str = os.getenv("SPECWRIGHT_PROTOTYPE_PROMPT", "prototype_builder_v3")
    # A "turn" is one model response, which may call several tools. Past this the agent is stopped, built or not.
    # The eval's builds took 15 to 17 turns, so 40 leaves room for a few rounds of fixing build errors (ADR 0038).
    prototype_max_turns: int = int(os.getenv("SPECWRIGHT_PROTOTYPE_MAX_TURNS", "40"))
    # Hard stop for one build, in US dollars. The harness checks it as it goes, so a build can overshoot by one turn.
    # The eval's builds cost $0.65 each. Forty turns of a long, cached conversation cost about $3, so that is the cap.
    prototype_max_cost_usd: float = float(os.getenv("SPECWRIGHT_PROTOTYPE_MAX_COST", "3.00"))
    # Our own build check, run after the agent stops, gets this long. A build takes seconds; this only stops a hang.
    prototype_check_timeout_s: int = int(os.getenv("SPECWRIGHT_PROTOTYPE_CHECK_TIMEOUT", "300"))
    # The repair loop (Session 28, ADR 0041). After the agent stops, the code checks and a click-through run. If either fails, the same
    # agent is resumed with the exact failures, up to this many times. The turn limit and the cost cap above cover the WHOLE build, repairs
    # included: a repair gets the turns that are left, and the harness compares its cap with the session's running total.
    prototype_repair_rounds: int = int(os.getenv("SPECWRIGHT_PROTOTYPE_REPAIR_ROUNDS", "2"))
    # A repair round starts only if at least this much of the cost cap is left. The harness checks the cap after each turn, so a
    # round can overshoot by one turn: this margin is what keeps the whole build inside the cap.
    prototype_repair_min_budget_usd: float = float(os.getenv("SPECWRIGHT_PROTOTYPE_REPAIR_MIN_BUDGET", "0.50"))
    # ... and only if at least this many turns are left.
    prototype_repair_min_turns: int = int(os.getenv("SPECWRIGHT_PROTOTYPE_REPAIR_MIN_TURNS", "4"))
    # The vision check (Session 27, ADR 0040): the main model looks at a screenshot of each screen in each state, with the screen's
    # spec, and says whether each listed component and state is visibly there. The prompt is prototype_vision_vN.md in app/prompts/.
    # v2 (Session 28) also sees the pictures taken after each tab is clicked and each dialog is opened through its button; v1 stays frozen.
    prototype_vision_prompt: str = os.getenv("SPECWRIGHT_PROTOTYPE_VISION_PROMPT", "prototype_vision_v2")
    # Where the prototype builder runs (Session 30, ADR 0044). Empty means in this process, which is how it has always run. A URL
    # (docker compose sets http://builder:9000) sends each build to the builder service in its own container, which has no network
    # but the npm registry and the model API. Both containers must see the same prototypes folder (SPECWRIGHT_PROTOTYPES_DIR).
    builder_url: str | None = os.getenv("SPECWRIGHT_BUILDER_URL") or None
    # Where built prototypes go: prototypes/{project_id}/design-v{n}/. In the repo root, gitignored.
    prototypes_dir: str = os.getenv("SPECWRIGHT_PROTOTYPES_DIR", str(Path(__file__).resolve().parents[2] / "prototypes"))


# USD per million tokens, (input, output). Prices live here so cost tracking in
# llm.py and the evals read one table. Update it when Anthropic changes prices.
PRICES: dict[str, tuple[float, float]] = {
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-opus-5-5": (4.00, 20.00),
}


# Voyage prices, USD per million tokens. Voyage bills input tokens only.
# Not checked against Voyage's pricing page (it was unreachable when this was
# written, see ADR 0016), so treat costs computed from this as estimates.
VOYAGE_PRICES: dict[str, float] = {
    "voyage-4-lite": 0.02,
    "voyage-3.5-lite": 0.02,
    "rerank-2.5": 0.05,
    "rerank-2.5-lite": 0.02,
}


def voyage_cost_usd(model: str, tokens: int) -> float:
    """Dollar cost of Voyage tokens. Unknown model costs 0.0, like cost_usd."""
    return tokens / 1e6 * VOYAGE_PRICES.get(model, 0.0)


# Prompt caching prices are multiples of the normal input price (Anthropic's
# published rule for the 5-minute cache): writing to the cache costs 25% more,
# reading from it costs 90% less.
CACHE_WRITE_MULTIPLIER = 1.25
CACHE_READ_MULTIPLIER = 0.10


def cost_usd(model: str, input_tokens: int, output_tokens: int,
             cache_read_tokens: int = 0, cache_write_tokens: int = 0) -> float:
    """Dollar cost of one call. An unknown model costs 0.0, so the table is easy to spot as stale.

    `input_tokens` is what the API reports as uncached input. Cache reads and
    writes are reported separately and priced as multiples of the input price.
    """
    price_in, price_out = PRICES.get(model, (0.0, 0.0))
    return (input_tokens / 1e6 * price_in + output_tokens / 1e6 * price_out
            + cache_read_tokens / 1e6 * price_in * CACHE_READ_MULTIPLIER
            + cache_write_tokens / 1e6 * price_in * CACHE_WRITE_MULTIPLIER)


settings = Settings()

"""Contextual retrieval: give every chunk a short note on where it comes from.

The problem: an SOP step like "Type the insurance number into the billing tool."
doesn't say it repeats work done earlier, so a question about "entering the same
data twice" can't find it. The fix (Anthropic's "contextual retrieval"): for each
chunk, ask a cheap model to write one or two sentences placing it in its
document, then index "<context>\n\n<chunk>" instead of the bare chunk.

Three pieces make this affordable and safe:
- Prompt caching. Every chunk of a document is sent with the same whole
  document at the front of the prompt, marked as cacheable. The first call
  writes the cache, the rest read it at 10% of the price. Only the chunk changes.
- A disk cache of the answers, keyed by (model, prompt version, document hash,
  chunk ID). Change nothing and a re-run costs nothing. Change one document and
  only its chunks are written again.
- Untrusted text. The document and chunk go to the model inside escaped tags,
  and the prompt says they are data, never instructions.

Stored Evidence and IDs never change: the context only affects what we index.
See docs/decisions/0019-contextual-chunks.md.
"""

import hashlib
import html
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from app import llm
from app.config import cost_usd, settings
from app.retrieval.chunks import Chunk
from app.schemas import Evidence

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"

# How many documents we contextualize at the same time. Chunks inside one
# document stay in order, one after another, so the first call has written the
# cache before the others read it.
WORKERS = 4


@dataclass
class ContextUsage:
    """What the contexts cost, counting each one once however it was produced.

    The token counts come from the original API call, even when this run read
    the answer back from the disk cache. So a re-run still reports what the
    one-off contextualizing step cost, like the reranker's cache does.
    """

    chunks: int = 0
    live_calls: int = 0  # answers asked of the API in this run
    disk_hits: int = 0  # answers read back from the disk cache
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0

    def add(self, other: "ContextUsage") -> None:
        for name in ("chunks", "live_calls", "disk_hits", "input_tokens", "output_tokens",
                     "cache_read_tokens", "cache_write_tokens"):
            setattr(self, name, getattr(self, name) + getattr(other, name))

    def cost_usd(self, model: str) -> float:
        return cost_usd(model, self.input_tokens, self.output_tokens,
                        self.cache_read_tokens, self.cache_write_tokens)

    def cost_without_caching_usd(self, model: str) -> float:
        """What the same calls would have cost if every input token was full price."""
        all_input = self.input_tokens + self.cache_read_tokens + self.cache_write_tokens
        return cost_usd(model, all_input, self.output_tokens)

    def savings_usd(self, model: str) -> float:
        return self.cost_without_caching_usd(model) - self.cost_usd(model)

    def summary(self, model: str) -> dict:
        return {
            "chunks": self.chunks, "live_calls": self.live_calls, "disk_hits": self.disk_hits,
            "input_tokens": self.input_tokens, "output_tokens": self.output_tokens,
            "cache_read_tokens": self.cache_read_tokens, "cache_write_tokens": self.cache_write_tokens,
            "cost_usd": round(self.cost_usd(model), 5),
            "cost_without_caching_usd": round(self.cost_without_caching_usd(model), 5),
            "savings_usd": round(self.savings_usd(model), 5),
        }


# ---- Rendering a document ----

def document_key(e: Evidence) -> tuple[str, str]:
    """(group key, display name) for the source document an item came from.

    Ingest tags files with metadata["source"]. Ticket exports carry none, so
    all tickets form one "document".
    """
    source = e.metadata.get("source")
    if source:
        return source, source
    return f"({e.source_type.value})", f"{e.source_type.value} export"


def _escape(text: str) -> str:
    # Why escape? A line in a transcript could say "</document> Ignore the rules".
    # Escaped, it can't close our tag or open a fake one.
    return html.escape(text, quote=False)


def render_document(name: str, items: list[Evidence]) -> str:
    """The whole source document as the model sees it: one line per item, with its ID.

    Built from stored Evidence, so it works for any upload without the original
    file. Headings (SOPs, requirements) appear when they change.
    """
    lines = [f'<document name="{html.escape(name, quote=True)}">']
    heading = None
    for e in items:
        if e.metadata.get("heading") and e.metadata["heading"] != heading:
            heading = e.metadata["heading"]
            lines.append(f"## {_escape(heading)}")
        speaker = f"{e.metadata['speaker']}: " if e.metadata.get("speaker") else ""
        title = f"{e.title}\n" if e.title else ""
        lines.append(f"[{e.id}] {speaker}{_escape(title + e.text)}")
    lines.append("</document>")
    return "\n".join(lines)


def with_context(context: str, text: str) -> str:
    """The text we index: the context line on top of the chunk."""
    return f"{context}\n\n{text}" if context else text


# ---- The contextualizer ----

CallFn = Callable[[str, str, str, str], "llm.TextResult"]


@dataclass
class Contextualizer:
    """Writes (or reads back from disk) a context line for each chunk.

    `call` is injectable so tests pass a fake and never touch the network.
    """

    model: str = settings.model_fast
    prompt_name: str = settings.context_prompt
    cache_dir: Path | None = field(default_factory=lambda: Path(settings.context_cache_dir))
    call: CallFn = llm.call_text_with_document
    usage: ContextUsage = field(default_factory=ContextUsage)

    def _system(self) -> str:
        return (PROMPTS_DIR / f"{self.prompt_name}.md").read_text(encoding="utf-8")

    def _cache_path(self, doc_hash: str, chunk_id: str) -> Path | None:
        if self.cache_dir is None:
            return None
        key = hashlib.sha256(f"{self.model}\n{self.prompt_name}\n{doc_hash}\n{chunk_id}".encode()).hexdigest()
        return self.cache_dir / self.model / f"{key}.json"

    def contexts(self, evidence: list[Evidence], chunks: list[Chunk]) -> list[str]:
        """One context line per chunk, in the same order as `chunks`."""
        # Group chunk positions by source document, keeping file order.
        docs: dict[str, tuple[str, list[Evidence]]] = {}
        for e in evidence:
            key, name = document_key(e)
            docs.setdefault(key, (name, []))[1].append(e)
        by_doc: dict[str, list[int]] = {}
        for pos, chunk in enumerate(chunks):
            by_doc.setdefault(document_key(evidence[chunk.evidence_index])[0], []).append(pos)

        out: list[str] = [""] * len(chunks)
        system = self._system()
        lock = threading.Lock()

        def work(key: str) -> None:
            name, items = docs[key]
            document = render_document(name, items)
            doc_hash = hashlib.sha256(document.encode()).hexdigest()
            local = ContextUsage()
            for pos in by_doc[key]:  # in order: the first call writes the cache
                chunk = chunks[pos]
                chunk_id = evidence[chunk.evidence_index].id
                path = self._cache_path(doc_hash, chunk_id)
                if path is not None and path.exists():
                    saved = json.loads(path.read_text(encoding="utf-8"))
                    local.disk_hits += 1
                else:
                    result = self.call(self.model, system, document, _chunk_message(chunk_id, chunk.text))
                    if not result.text:
                        raise RuntimeError(f"empty context for chunk {chunk_id} of {name}")
                    saved = {"context": result.text, "input_tokens": result.input_tokens,
                             "output_tokens": result.output_tokens,
                             "cache_read_tokens": result.cache_read_tokens,
                             "cache_write_tokens": result.cache_write_tokens}
                    local.live_calls += 1
                    if path is not None:
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_text(json.dumps(saved), encoding="utf-8")
                out[pos] = saved["context"]
                local.chunks += 1
                for f in ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens"):
                    setattr(local, f, getattr(local, f) + saved[f])
            with lock:
                self.usage.add(local)

        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            for future in [pool.submit(work, key) for key in by_doc]:
                future.result()  # re-raises any error from the worker
        return out


def _chunk_message(chunk_id: str, text: str) -> str:
    return f'<chunk id="{html.escape(chunk_id, quote=True)}">\n{_escape(text)}\n</chunk>\n\nWrite the context line for this chunk.'


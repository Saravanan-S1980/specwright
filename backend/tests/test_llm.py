"""Tests for llm.py. No API key needed: we swap in a fake Anthropic client."""

import json
from types import SimpleNamespace

import pytest

from app import llm
from app.schemas import ProblemList

GOOD_INPUT = {
    "problems": [{
        "title": "Reminders arrive late",
        "description": "Patients get the reminder after the visit.",
        "persona": "patient",
        "severity": "high",
        "evidence_ids": ["T-1", "T-2"],
    }]
}


def tool_response(tool_input, name="submit_problemlist"):
    """Build an object shaped like an Anthropic Message with one tool call."""
    block = SimpleNamespace(type="tool_use", id="toolu_1", name=name, input=tool_input)
    return SimpleNamespace(
        content=[block],
        stop_reason="tool_use",
        usage=SimpleNamespace(input_tokens=100, output_tokens=50),
    )


def text_response(text="Here are the problems..."):
    """A reply where Claude wrote prose instead of calling the tool."""
    return SimpleNamespace(
        content=[SimpleNamespace(type="text", text=text)],
        stop_reason="end_turn",
        usage=SimpleNamespace(input_tokens=100, output_tokens=20),
    )


class FakeClient:
    """Returns the queued responses in order and records every request."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.messages = self  # so client.messages.create(...) works

    def create(self, **kwargs):
        # Copy the messages list: llm.py keeps appending to the same list.
        self.calls.append({**kwargs, "messages": list(kwargs["messages"])})
        return self.responses.pop(0)


@pytest.fixture
def fake(monkeypatch, tmp_path):
    """Install a fake client and point traces at a temp file."""
    monkeypatch.setattr(llm, "TRACE_PATH", tmp_path / "calls.jsonl")

    def install(*responses):
        client = FakeClient(responses)
        monkeypatch.setattr(llm, "_get_client", lambda: client)
        return client

    return install


def read_traces(tmp_path):
    lines = (tmp_path / "calls.jsonl").read_text().splitlines()
    return [json.loads(line) for line in lines]


def test_returns_validated_model(fake):
    client = fake(tool_response(GOOD_INPUT))
    result = llm.call_structured("m", "sys", "user text", ProblemList)

    assert isinstance(result, ProblemList)
    assert result.problems[0].evidence_ids == ["T-1", "T-2"]
    assert len(client.calls) == 1


def test_request_defines_one_strict_tool_from_the_schema(fake):
    client = fake(tool_response(GOOD_INPUT))
    llm.call_structured("my-model", "sys", "user text", ProblemList)

    call = client.calls[0]
    assert call["model"] == "my-model"
    assert call["tool_choice"] == {"type": "auto"}
    [tool] = call["tools"]
    assert tool["name"] == "submit_problemlist"
    assert tool["strict"] is True
    assert "problems" in tool["input_schema"]["properties"]
    assert "submit_problemlist" in call["system"]


def test_schema_is_strict_compatible():
    schema = llm.tool_schema(ProblemList)
    text = json.dumps(schema)
    # Problem.evidence_ids has min_length=1, which strict mode can't enforce.
    assert "minItems" not in text
    assert schema["additionalProperties"] is False
    assert schema["$defs"]["Problem"]["additionalProperties"] is False


def test_retries_once_on_validation_error(fake):
    bad = {"problems": [{**GOOD_INPUT["problems"][0], "evidence_ids": []}]}
    client = fake(tool_response(bad), tool_response(GOOD_INPUT))

    result = llm.call_structured("m", "sys", "user text", ProblemList)

    assert result.problems[0].title == "Reminders arrive late"
    assert len(client.calls) == 2
    # The retry tells Claude what was wrong, as a tool_result marked as an error.
    feedback = client.calls[1]["messages"][-1]["content"][0]
    assert feedback["type"] == "tool_result"
    assert feedback["is_error"] is True


def test_retries_when_claude_skips_the_tool(fake):
    client = fake(text_response(), tool_response(GOOD_INPUT))
    result = llm.call_structured("m", "sys", "user text", ProblemList)

    assert isinstance(result, ProblemList)
    assert len(client.calls) == 2


def test_raises_after_second_failure(fake):
    bad = {"problems": "not a list"}
    fake(tool_response(bad), tool_response(bad))

    with pytest.raises(llm.StructuredOutputError):
        llm.call_structured("m", "sys", "user text", ProblemList)


def test_logs_every_call(fake, tmp_path):
    bad = {"problems": "not a list"}
    fake(tool_response(bad), tool_response(GOOD_INPUT))
    llm.call_structured("my-model", "sys", "user text", ProblemList)

    traces = read_traces(tmp_path)
    assert [t["attempt"] for t in traces] == [1, 2]
    first = traces[0]
    assert first["model"] == "my-model"
    assert first["input_tokens"] == 100
    assert first["output_tokens"] == 50
    assert first["latency_ms"] >= 0
    # "my-model" isn't in the price table, so it costs 0.0 rather than crashing.
    assert first["cost_usd"] == 0.0


def test_trace_records_cost_for_known_model(fake, tmp_path):
    fake(tool_response(GOOD_INPUT))
    llm.call_structured("claude-sonnet-5-5", "sys", "user text", ProblemList)

    # 100 in at $2/M plus 50 out at $10/M
    assert read_traces(tmp_path)[0]["cost_usd"] == pytest.approx(0.0007)


def test_client_gets_key_from_settings(monkeypatch):
    seen = {}
    monkeypatch.setattr(llm, "Anthropic", lambda api_key: seen.setdefault("key", api_key))
    monkeypatch.setattr(llm, "settings", SimpleNamespace(api_key="sk-test"))
    llm._get_client()
    assert seen["key"] == "sk-test"


# ---- call_text_with_document (prompt caching) ----

def cached_response(text="  A short context.  ", read=900, write=0):
    return SimpleNamespace(
        content=[SimpleNamespace(type="text", text=text)],
        stop_reason="end_turn",
        usage=SimpleNamespace(input_tokens=30, output_tokens=40,
                              cache_read_input_tokens=read, cache_creation_input_tokens=write),
    )


def test_document_goes_first_and_is_marked_cacheable(fake):
    client = fake(cached_response())
    llm.call_text_with_document("m", "the rules", "<document>doc</document>", "which chunk?")
    call = client.calls[0]
    assert call["system"] == "the rules"
    blocks = call["messages"][0]["content"]
    # Document first with the cache marker, the changing question after it.
    assert blocks[0] == {"type": "text", "text": "<document>doc</document>", "cache_control": {"type": "ephemeral"}}
    assert blocks[1] == {"type": "text", "text": "which chunk?"}
    assert "tools" not in call


def test_text_result_splits_cache_tokens_and_strips_text(fake):
    fake(cached_response(read=900, write=0), cached_response(read=0, write=900))
    hit = llm.call_text_with_document("claude-haiku-5-5", "s", "d", "q")
    write = llm.call_text_with_document("claude-haiku-5-5", "s", "d", "q")
    assert hit.text == "A short context."
    assert (hit.input_tokens, hit.output_tokens, hit.cache_read_tokens, hit.cache_write_tokens) == (30, 40, 900, 0)
    assert write.cache_write_tokens == 900
    # a read is cheaper than a write
    assert hit.cost("claude-haiku-5-5") < write.cost("claude-haiku-5-5")


def test_missing_cache_fields_count_as_zero(fake):
    fake(SimpleNamespace(content=[SimpleNamespace(type="text", text="ok")], stop_reason="end_turn",
                         usage=SimpleNamespace(input_tokens=5, output_tokens=5,
                                               cache_read_input_tokens=None, cache_creation_input_tokens=None)))
    r = llm.call_text_with_document("m", "s", "d", "q")
    assert (r.cache_read_tokens, r.cache_write_tokens) == (0, 0)


def test_cached_call_is_traced_with_cache_tokens(fake, tmp_path):
    fake(cached_response(read=900))
    llm.call_text_with_document("claude-haiku-5-5", "s", "d", "q")
    trace = read_traces(tmp_path)[0]
    assert trace["cache_read_tokens"] == 900 and trace["cache_write_tokens"] == 0
    assert trace["cost_usd"] > 0


# --- call_with_tools: one turn of an agent loop (Session 18) ---

def agent_response():
    blocks = [SimpleNamespace(type="text", text="Reading the items."),
              SimpleNamespace(type="tool_use", id="toolu_9", name="get_evidence", input={"ids": ["T-1"]})]
    return SimpleNamespace(
        content=blocks, stop_reason="tool_use",
        usage=SimpleNamespace(input_tokens=1000, output_tokens=100,
                              cache_read_input_tokens=None, cache_creation_input_tokens=None),
    )


def test_call_with_tools_returns_blocks_tokens_and_cost(fake, tmp_path):
    client = fake(agent_response())
    tools = [{"name": "get_evidence", "description": "d", "input_schema": {"type": "object"}}]
    turn = llm.call_with_tools("claude-opus-5-5", "sys", [{"role": "user", "content": "hi"}], tools, effort="high")

    assert turn.text == "Reading the items."
    assert [c.name for c in turn.tool_calls] == ["get_evidence"]
    assert turn.cost("claude-opus-5-5") == pytest.approx(0.006)  # $4 per million in, $20 out
    call = client.calls[0]
    assert call["tool_choice"] == {"type": "auto"}  # Opus 5.5 rejects a forced tool
    assert call["output_config"] == {"effort": "high"}
    assert "thinking" not in call  # Opus 5.5 can't switch thinking off, so we leave the default
    assert call["tools"] == tools
    trace = read_traces(tmp_path)[0]
    assert trace["output_model"] == "tool_turn" and trace["cost_usd"] == 0.006


def test_write_trace_can_use_another_file(tmp_path):
    llm.write_trace({"a": 1}, path=tmp_path / "other.jsonl")
    assert json.loads((tmp_path / "other.jsonl").read_text()) == {"a": 1}

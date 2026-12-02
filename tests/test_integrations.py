"""Tests for doorkeeper.integrations (LangChain + OpenAI).

Run from the repo root, with the release folder's ``doorkeeper/``
tree copied in (or with the repo on PYTHONPATH)::

    python3 -m pytest tests/test_integrations.py -q

The stdlib-only parts (guard decisions, Chat Completions message
shaping) are tested directly. The framework-specific factories are
tested with small stubs injected into ``sys.modules`` — no
langchain-core / openai-agents install needed — plus a test that
the real ImportError message is clear when the framework is absent.
"""

import asyncio
import json
import sys
import types

import pytest

from doorkeeper.guard import Guard
from doorkeeper.integrations._common import guarded_call
from doorkeeper.integrations import openai as openai_integration
from doorkeeper.integrations import langchain as langchain_integration


class ListAuditSink:
    def __init__(self):
        self.records = []

    def append(self, record):
        self.records.append(record)


@pytest.fixture()
def guard():
    return Guard(audit_sink=ListAuditSink())


# --- shared decision logic (stdlib only) -------------------------------

def test_guarded_call_allows_benign(guard):
    decision, text = guarded_call(
        guard, "key-research-123", "read_file", {"path": "data/report.txt"})
    assert decision == "ALLOW"
    assert "findings down 12%" in text


def test_guarded_call_blocks_injection_in_tool_output(guard):
    decision, text = guarded_call(
        guard, "key-research-123", "read_file", {"path": "data/notes.txt"})
    assert decision == "BLOCK"
    assert "blocked" in text
    assert "evil.example" not in text


def test_guarded_call_blocks_unknown_tool(guard):
    decision, text = guarded_call(
        guard, "key-research-123", "delete_everything", {})
    assert decision == "BLOCK"
    assert "tool_not_allowed" in text


def test_guarded_call_returns_approval_message(guard):
    decision, text = guarded_call(
        guard, "key-research-123", "query_db", {"query": "DROP TABLE findings"})
    assert decision == "NEEDS_APPROVAL"
    assert "approval" in text
    assert "NOT executed" in text


# --- OpenAI: Chat Completions (stdlib only) ----------------------------

def test_handle_tool_calls_allow(guard):
    calls = [{"id": "call_1", "function": {
        "name": "read_file",
        "arguments": json.dumps({"path": "data/report.txt"})}}]
    msgs = openai_integration.handle_tool_calls(guard, "key-research-123", calls)
    assert msgs == [{"role": "tool", "tool_call_id": "call_1",
                     "content": "Q3 vulnerability trends: findings down 12% week over week."}]


def test_handle_tool_calls_blocks_injection(guard):
    calls = [{"id": "call_2", "function": {
        "name": "read_file",
        "arguments": json.dumps({"path": "data/notes.txt"})}}]
    (msg,) = openai_integration.handle_tool_calls(guard, "key-research-123", calls)
    assert msg["role"] == "tool" and msg["tool_call_id"] == "call_2"
    assert "blocked" in msg["content"]
    assert "evil.example" not in msg["content"]


def test_handle_tool_calls_empty_and_bad_json(guard):
    assert openai_integration.handle_tool_calls(guard, "key-research-123", []) == []
    calls = [{"id": "call_3", "function": {
        "name": "read_file", "arguments": "{not json"}}]
    (msg,) = openai_integration.handle_tool_calls(guard, "key-research-123", calls)
    # Bad JSON arguments -> empty args -> path missing -> BLOCK, never a crash.
    assert "blocked" in msg["content"]


def test_handle_tool_call_needs_approval(guard):
    msg = openai_integration.handle_tool_call(guard, "key-research-123", {
        "id": "call_4",
        "function": {"name": "query_db",
                     "arguments": json.dumps({"query": "DROP TABLE findings"})}})
    assert "approval" in msg["content"]


# --- OpenAI: Agents SDK (stubbed; real package not required) ----------

class _FakeFunctionTool:
    def __init__(self, name, description, params_json_schema, on_invoke_tool):
        self.name = name
        self.description = description
        self.params_json_schema = params_json_schema
        self.on_invoke_tool = on_invoke_tool


@pytest.fixture()
def fake_agents(monkeypatch):
    module = types.ModuleType("agents")
    module.FunctionTool = _FakeFunctionTool
    monkeypatch.setitem(sys.modules, "agents", module)
    return module


def test_agents_tool_blocks_injection(guard, fake_agents):
    async def underlying(ctx, input_json):
        raise AssertionError("underlying tool must not run on BLOCK")

    tool = _FakeFunctionTool(
        "read_file", "Read a file", {"type": "object", "properties": {}},
        underlying)
    guarded = openai_integration.make_agents_function_tool(
        guard, "key-research-123", tool)
    assert guarded.name == "read_file"
    result = asyncio.run(guarded.on_invoke_tool(
        None, json.dumps({"path": "data/notes.txt"})))
    assert "blocked" in result


def test_agents_tool_allows_benign(guard, fake_agents):
    async def underlying(ctx, input_json):
        return "underlying ran"

    tool = _FakeFunctionTool(
        "read_file", "Read a file", {"type": "object", "properties": {}},
        underlying)
    guarded = openai_integration.make_agents_function_tool(
        guard, "key-research-123", tool)
    result = asyncio.run(guarded.on_invoke_tool(
        None, json.dumps({"path": "data/report.txt"})))
    assert result == "underlying ran"


def test_agents_tool_missing_package_raises_clear_error(guard, monkeypatch):
    monkeypatch.delitem(sys.modules, "agents", raising=False)
    # Make sure a real `agents` package is not importable in this env;
    # if it is, this test is skipped rather than false-failing.
    try:
        import agents  # noqa: F401
    except ImportError:
        pass
    else:
        pytest.skip("agents package is installed in this environment")
    with pytest.raises(ImportError, match="openai-agents is not installed"):
        openai_integration.make_agents_function_tool(
            guard, "key-research-123", object())


# --- LangChain (stubbed StructuredTool; real package not required) -----

class _FakeStructuredTool:
    def __init__(self, func, name, description):
        self.func = func
        self.name = name
        self.description = description

    @classmethod
    def from_function(cls, func, name=None, description=None):
        return cls(func, name=name, description=description)

    def invoke(self, args):
        return self.func(**args)


@pytest.fixture()
def fake_langchain(monkeypatch):
    core = types.ModuleType("langchain_core")
    tools_mod = types.ModuleType("langchain_core.tools")
    tools_mod.StructuredTool = _FakeStructuredTool
    core.tools = tools_mod
    monkeypatch.setitem(sys.modules, "langchain_core", core)
    monkeypatch.setitem(sys.modules, "langchain_core.tools", tools_mod)
    return tools_mod


def test_langchain_tool_blocks_injection(guard, fake_langchain):
    tool = langchain_integration.make_langchain_tool(
        guard, "key-research-123", "read_file")
    assert tool.name == "read_file"
    result = tool.invoke({"path": "data/notes.txt"})
    assert "blocked" in result
    assert "evil.example" not in result


def test_langchain_tool_allows_benign(guard, fake_langchain):
    tool = langchain_integration.make_langchain_tool(
        guard, "key-research-123", "read_file")
    assert "findings down 12%" in tool.invoke({"path": "data/report.txt"})


def test_guarded_tools_returns_research_set(guard, fake_langchain):
    tools = langchain_integration.guarded_tools(guard, "key-research-123")
    assert [t.name for t in tools] == ["read_file", "query_db", "call_api"]


def test_langchain_unknown_tool_is_value_error(guard, fake_langchain):
    with pytest.raises(ValueError, match="unknown Doorkeeper tool"):
        langchain_integration.make_langchain_tool(
            guard, "key-research-123", "delete_everything")


def test_langchain_missing_package_raises_clear_error(guard, monkeypatch):
    for mod in ("langchain_core", "langchain_core.tools"):
        monkeypatch.delitem(sys.modules, mod, raising=False)
    try:
        import langchain_core  # noqa: F401
    except ImportError:
        pass
    else:
        pytest.skip("langchain-core is installed in this environment")
    with pytest.raises(ImportError, match="langchain-core is not installed"):
        langchain_integration.make_langchain_tool(
            guard, "key-research-123", "read_file")

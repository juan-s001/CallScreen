"""Doorkeeper + LangChain (langchain-core) — drop-in guarded tools.

LangChain is not a dependency of Doorkeeper. This module imports
``langchain_core`` lazily, inside the factory functions, so importing
``doorkeeper`` never requires it. If it is not installed you get a
clear error telling you how to install it, not an import failure
at startup.

Usage::

    pip install langchain-core

    from doorkeeper.guard import Guard
    from doorkeeper.integrations.langchain import guarded_tools

    guard = Guard()
    tools = guarded_tools(guard, agent_key="key-research-123")
    # tools is [read_file, query_db, call_api] as LangChain tools.
    # Give them to an agent exactly as you would unguarded tools:
    #
    #   agent = create_react_agent(model, tools)
    #
    # Every call the agent makes goes through guard.handle() first.
    # On BLOCK / NEEDS_APPROVAL the agent gets the explanation as the
    # tool result — the tool never ran, and no tool output leaks.

    # Or a single tool:
    from doorkeeper.integrations.langchain import make_langchain_tool
    read_file = make_langchain_tool(
        guard, "key-research-123", "read_file",
        "Read a file inside the data/ sandbox.")

Only Doorkeeper's four known tools can be wrapped (see
``doorkeeper.policy.KNOWN_TOOLS``): ``read_file``, ``query_db``,
``call_api``, ``run_command``. Anything else is a ``ValueError`` —
a guard cannot protect a tool it does not know.
"""

from __future__ import annotations

from ._common import guarded_call

_KNOWN_TOOLS = ("read_file", "query_db", "call_api", "run_command")

_DESCRIPTIONS = {
    "read_file": "Read a file inside the data/ sandbox.",
    "query_db": "Run a read-only query. Destructive queries need human approval.",
    "call_api": "Call an allowed internal API host.",
    "run_command": "Run an allowed sandboxed command.",
}


def _require_langchain_core():
    try:
        from langchain_core.tools import StructuredTool
    except ImportError as exc:  # pragma: no cover - exercised in tests via stub
        raise ImportError(
            "langchain-core is not installed. Install it to use the "
            "LangChain integration: pip install langchain-core "
            "(Doorkeeper itself has no hard dependency on it)."
        ) from exc
    return StructuredTool


def _make_func(guard, agent_key, tool_name):
    """A plain function with a real signature, for StructuredTool.

    StructuredTool infers the tool's argument schema from the
    function's signature, so each tool gets an explicit, typed
    wrapper instead of a generic **kwargs catch-all.
    """
    if tool_name == "read_file":
        def read_file(path: str) -> str:
            _, text = guarded_call(guard, agent_key, "read_file", {"path": path})
            return text
        return read_file
    if tool_name == "query_db":
        def query_db(query: str) -> str:
            _, text = guarded_call(guard, agent_key, "query_db", {"query": query})
            return text
        return query_db
    if tool_name == "call_api":
        def call_api(host: str, endpoint: str = "status") -> str:
            _, text = guarded_call(
                guard, agent_key, "call_api",
                {"host": host, "endpoint": endpoint})
            return text
        return call_api
    if tool_name == "run_command":
        def run_command(command: str) -> str:
            _, text = guarded_call(
                guard, agent_key, "run_command", {"command": command})
            return text
        return run_command
    raise ValueError(f"unknown Doorkeeper tool: {tool_name!r}")


def make_langchain_tool(guard, agent_key, tool_name, description=None):
    """Wrap one Doorkeeper tool as a LangChain ``StructuredTool``.

    Args:
        guard: a ``doorkeeper.guard.Guard``.
        agent_key: the agent's key, e.g. ``"key-research-123"``.
        tool_name: one of ``read_file``, ``query_db``, ``call_api``,
            ``run_command``.
        description: tool description shown to the model. Defaults
            to a short built-in description per tool.

    Raises:
        ImportError: if ``langchain-core`` is not installed.
        ValueError: if ``tool_name`` is not a known Doorkeeper tool.
    """
    if tool_name not in _KNOWN_TOOLS:
        raise ValueError(
            f"unknown Doorkeeper tool: {tool_name!r} "
            f"(known tools: {', '.join(_KNOWN_TOOLS)})"
        )
    StructuredTool = _require_langchain_core()
    func = _make_func(guard, agent_key, tool_name)
    return StructuredTool.from_function(
        func,
        name=tool_name,
        description=description or _DESCRIPTIONS[tool_name],
    )


def guarded_tools(guard, agent_key, tool_names=("read_file", "query_db", "call_api")):
    """Guarded LangChain tools for the given agent, in one call.

    Defaults to the research agent's tools (no ``run_command`` —
    the research policy does not allow it). Pass ``tool_names``
    explicitly to change the set; every name must be allowed by
    the agent's policy, or calls to it will BLOCK with
    ``tool_not_allowed``.
    """
    return [make_langchain_tool(guard, agent_key, name) for name in tool_names]

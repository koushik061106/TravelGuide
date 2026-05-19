"""
TravelGuide Agent brain — Phase 2.

Wires together:
  - ChatOpenAI via OpenRouter
  - Tool registry  (tools/registry.py) — all 4 Phase 1+2 tools
  - Conversation memory via MemorySaver checkpointer (LangChain 1.3.0+)
  - langchain.agents.create_agent  (replaces AgentExecutor in LangChain 1.3.0)

Tools bound to the agent (Phase 1 + Phase 2)
--------------------------------------------
  Phase 1: split_squad_budget, check_mountain_weather
  Phase 2: plan_day_itinerary, lookup_local_customs

LangChain 1.3.0 Migration notes
--------------------------------
* ``AgentExecutor`` and ``create_tool_calling_agent`` were removed; the new
  entry-point is ``langchain.agents.create_agent`` which returns a
  ``CompiledStateGraph`` (LangGraph-backed).
* ``ConversationBufferWindowMemory`` / ``langchain.memory`` were removed;
  multi-turn memory is now managed by passing a ``MemorySaver`` checkpointer
  and a ``thread_id`` in the invocation config.
* Namespace collision guard: this file lives inside the local ``agent/``
  package, so all LangChain imports use their full package paths (not
  ``from agent import ...``) to avoid any shadowing.
"""

from __future__ import annotations

from typing import Any

from langchain.agents import create_agent          # LangChain 1.3.0+ API
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph.state import CompiledStateGraph

# Local package imports — use explicit relative imports so Python resolves
# them against the local ``agent/`` package, not any installed ``agent`` dist.
from .memory import build_checkpointer
from .prompts import SYSTEM_PROMPT
from tools.registry import get_tools
from utils.config import settings
from utils.logger import get_logger

logger = get_logger(__name__)

# A single, stable thread-id for the interactive REPL session.
# Each distinct conversation should use a different thread_id.
_DEFAULT_THREAD_ID = "travelguide-session-1"


def build_agent() -> CompiledStateGraph:
    """Construct and return a fully configured agent graph.

    Call once at startup; reuse the returned graph for all queries within
    the same session by passing the same ``thread_id`` in the config.

    Returns:
        CompiledStateGraph: LangGraph-backed agent ready for ``ainvoke`` /
        ``invoke`` calls.
    """
    # --- LLM ------------------------------------------------------------------
    # ChatOpenAI is used with OpenRouter as the backend.
    # base_url routes requests to OpenRouter instead of api.openai.com.
    # The model name must follow OpenRouter's "provider/model" format.
    llm = ChatOpenAI(
        model="openrouter/free",
        temperature=0.2,
        openai_api_key=settings.openrouter_api_key,
        base_url="https://openrouter.ai/api/v1",
    )

    # --- Tools ----------------------------------------------------------------
    # get_tools() returns all 4 registered tools (Phase 1 + Phase 2).
    # The assertion below catches any silent import failure at startup.
    tools = get_tools()
    _EXPECTED_TOOLS = {
        "split_squad_budget",
        "check_mountain_weather",
        "plan_day_itinerary",
        "lookup_local_customs",
    }
    loaded_names = {t.name for t in tools}
    missing = _EXPECTED_TOOLS - loaded_names
    if missing:
        raise RuntimeError(
            f"Agent startup failed — the following tools are missing from the registry: {missing}. "
            "Check tools/registry.py and the relevant tool files."
        )
    logger.info(
        "Loaded %d tools: %s",
        len(tools),
        sorted(loaded_names),
    )

    # --- Memory (MemorySaver checkpointer — replaces ConversationBufferWindowMemory)
    checkpointer = build_checkpointer()

    # --- Agent graph ----------------------------------------------------------
    # create_agent replaces the old create_tool_calling_agent + AgentExecutor
    # pattern. system_prompt replaces the ChatPromptTemplate system message.
    graph = create_agent(
        model=llm,
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
        debug=False,
        name="TravelGuideAgent",
    )

    logger.info("TravelGuide agent graph initialised successfully.")
    return graph


async def run_agent(
    graph: CompiledStateGraph,
    user_input: str,
    thread_id: str = _DEFAULT_THREAD_ID,
) -> dict[str, Any]:
    """Run the agent asynchronously with the given user input.

    Args:
        graph:      The CompiledGraph returned by build_agent().
        user_input: The human message to process.
        thread_id:  Identifies the conversation thread for memory continuity.
                    Use a unique value per user/session.

    Returns:
        dict containing at minimum 'output' (the agent's final text reply)
        and 'messages' (full message history for this invocation).
    """
    logger.info("User query: %s", user_input)

    config = {"configurable": {"thread_id": thread_id}}
    state = await graph.ainvoke({"messages": [("human", user_input)]}, config=config)

    # The final AI message is the last entry in state["messages"].
    last_message = state["messages"][-1]
    output_text = (
        last_message.content
        if hasattr(last_message, "content")
        else str(last_message)
    )

    logger.info("Agent response: %s", output_text)
    return {"output": output_text, "messages": state["messages"]}

"""
Tool registry — central list of all LangChain tools available to the agent.

To add a new tool:
  1. Create tools/<name>.py following the Phase 2 interface contract.
  2. Import it here and append to _TOOL_LIST.
  Agent picks it up automatically — no changes to agent.py needed.

Phase 1 tools: split_squad_budget, check_mountain_weather
Phase 2 tools: plan_day_itinerary, lookup_local_customs
"""

from langchain_core.tools import BaseTool

# Phase 1
from tools.budget import split_squad_budget
from tools.weather import check_mountain_weather

# Phase 2
from tools.customs import lookup_local_customs
from tools.itinerary import plan_day_itinerary

_TOOL_LIST: list[BaseTool] = [
    # Phase 1
    split_squad_budget,
    check_mountain_weather,
    # Phase 2
    plan_day_itinerary,
    lookup_local_customs,
]


def get_tools() -> list[BaseTool]:
    """Return the full list of registered tools for the AgentExecutor."""
    return _TOOL_LIST

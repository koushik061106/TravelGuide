# TravelGuide Agent — Cursor Build Prompt
> Paste this entire prompt at the start of every new Cursor session.
> Follow the Execution Rules at the bottom strictly.

---

## Project Overview
TravelGuide is a modular, autonomous AI agent for managing group squad trip
logistics — budgets, weather, itineraries, local rules, and bookings.
It is built as a single Python project with clean separation between the
agent brain, tools, schemas, and tests.

---

## Folder Structure (create exactly this)
/travelguide-agent
  ├── .env
  ├── requirements.txt
  ├── main.py
  ├── agent/
  │   ├── __init__.py
  │   ├── agent.py
  │   ├── memory.py
  │   └── prompts.py
  ├── schemas/
  │   ├── __init__.py
  │   ├── budget_schema.py
  │   └── weather_schema.py
  ├── tools/
  │   ├── __init__.py
  │   ├── registry.py
  │   ├── budget.py
  │   └── weather.py
  ├── utils/
  │   ├── __init__.py
  │   ├── config.py
  │   └── logger.py
  └── tests/
      ├── test_budget.py
      └── test_weather.py

---

## Tech Stack
- **Language:** Python 3.11+
- **AI Framework:** LangChain 0.2+, langchain-openai
- **Model:** `gpt-4o-mini` for the agent brain
- **Validation:** Pydantic v2 for all tool schemas
- **Environment:** python-dotenv
- **Logging:** Python `logging` module (structured, level=INFO)
- **Testing:** `pytest` with `pytest-mock`
- **Async:** All tools must be written as `async def` with `asyncio` support

---

## Agent Design

### Agent Type
Use **LangChain's `create_tool_calling_agent`**. 
This is the modern standard for function execution and allows parallel tool calling.

### Agent Brain (`agent/agent.py`)
- Load system prompt from `agent/prompts.py`
- Attach tools from `tools/registry.py`
- Use `ConversationBufferWindowMemory` (k=10) from `agent/memory.py`
- Wrap in `AgentExecutor` with:
  - `verbose=True`
  - `max_iterations=6`
  - `handle_parsing_errors=True`
  - `return_intermediate_steps=True`

### System Prompt (`agent/prompts.py`)
```python
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

SYSTEM_PROMPT = """
You are TravelGuide, an expert AI agent for group squad travel planning.
You help users split costs, check weather conditions, plan itineraries,
and navigate local rules for high-altitude and adventure destinations.

Always:
- Confirm the number of people and destination before running budget tools
- Warn users if weather conditions are severe before recommending travel
- Ask clarifying questions if the query is ambiguous
- Be concise, friendly, and direct

Never:
- Make up weather data — use only the check_mountain_weather tool
- Assume group size — always confirm it
"""

# Ensure the prompt template includes memory integration
prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    MessagesPlaceholder(variable_name="chat_history"),
    ("human", "{input}"),
    MessagesPlaceholder(variable_name="agent_scratchpad"),
])
Phase 1 Tools (Build These Now)
Tool 1 — split_squad_budget (tools/budget.py)
Purpose: Split total trip cost equally after deducting fixed transport fees.

Input Schema (schemas/budget_schema.py):

Python
class BudgetInput(BaseModel):
    total_cost: float = Field(..., description="Total trip cost in INR or USD")
    transport_fee: float = Field(..., description="Fixed transport cost to deduct first")
    num_people: int = Field(..., ge=1, le=50, description="Number of people splitting the cost")
    currency: str = Field(default="INR", description="Currency symbol, e.g. INR, USD")
Output Schema:

Python
class BudgetOutput(BaseModel):
    per_person_cost: float
    total_after_transport: float
    currency: str
    summary: str  # Human-readable sentence
Logic:

Raise ValueError if transport_fee >= total_cost

Raise ValueError if num_people < 1

Round per_person_cost to 2 decimal places

Tool 2 — check_mountain_weather (tools/weather.py)
Purpose: Return mock weather + travel advisory for a high-altitude destination.

Input Schema (schemas/weather_schema.py):

Python
class WeatherInput(BaseModel):
    destination: str = Field(..., description="Name of mountain/high-altitude destination")
    travel_date: str = Field(..., description="Date in YYYY-MM-DD format")
Output Schema:

Python
class WeatherOutput(BaseModel):
    destination: str
    temperature_celsius: int
    condition: str           # e.g. "Clear", "Snowstorm", "Foggy"
    wind_speed_kmh: int
    advisory: str            # e.g. "Safe to travel", "Avoid travel — storm warning"
    altitude_meters: int
Mock Database (hardcode these 5 destinations minimum):

Kedarnath, Manali, Leh-Ladakh, Roopkund, Chopta

For unknown destinations, return:

Python
{"advisory": "Destination not in database. Please verify conditions locally."}
Error Handling Strategy (apply everywhere)
Wrap every tool's core logic in try/except

Log all exceptions using utils/logger.py at ERROR level

Return structured error messages — never raise unhandled exceptions to the agent

Use handle_parsing_errors=True on AgentExecutor

All tool functions must return a str or serializable dict — never raw objects

Logging (utils/logger.py)
Python
# Every module imports this
from utils.logger import get_logger
logger = get_logger(__name__)

# Log at these points:
logger.info("Tool called: split_squad_budget | input=%s", input_dict)
logger.info("Tool result: %s", result_dict)
logger.error("Tool failed: %s | error=%s", tool_name, str(e))
Config (utils/config.py)
Load and validate these env vars on startup. Crash with a clear message if missing:

OPENAI_API_KEY

LOG_LEVEL (default to INFO)

CLI Entry Point (main.py)
Run an interactive loop: while True: input("You: ")

Pass user input to AgentExecutor.ainvoke({"input": user_input})

Print agent response with prefix TravelGuide: 

Exit on quit or exit

Catch KeyboardInterrupt gracefully

Requirements (requirements.txt)
Plaintext
langchain>=0.2.0
langchain-openai>=0.1.0
langchain-core>=0.2.0
pydantic>=2.0.0
python-dotenv
pytest
pytest-mock
beautifulsoup4
httpx
Tests (write these before marking Phase 1 complete)
tests/test_budget.py
Normal split: 10000 total, 2000 transport, 4 people → 2000.0 per person

USD currency label appears in summary

transport_fee >= total_cost raises ValueError

num_people = 0 raises ValueError

tests/test_weather.py
Known destination (Manali) returns valid WeatherOutput

Unknown destination returns advisory fallback string

Output always includes advisory key

Phase 2 — Interface Contracts (do not build yet, but design to these)
Each future tool must follow this interface so it plugs into tools/registry.py
without touching agent.py:

Python
# Every tool file must export:
tool_name: str              # snake_case identifier
tool_description: str       # One sentence, used in LangChain tool decorator
input_schema: BaseModel     # Pydantic v2 model
output_schema: BaseModel    # Pydantic v2 model
async def run(input: InputSchema) -> OutputSchema: ...
Planned Phase 2 tools:

plan_day_itinerary — space locations across N days with travel time gaps

lookup_local_customs — RAG over a local regulations/permits database

fetch_youtube_vlogs — YouTube Data API v3 search for trek/destination vlogs

get_bus_train_bookings — Playwright scraper for live sleeper/AC bus data
"""
TravelGuide — FastAPI HTTP layer (Phase 3 foundation).

Exposes the LangGraph agent over HTTP so any frontend (e.g. React on
localhost:3000) can talk to it without CORS blocks.

Endpoints
---------
POST /chat
    Body : { "message": "<user text>", "thread_id": "<optional session id>" }
    200  : { "response": "<agent reply>", "thread_id": "<thread_id used>" }
    422  : Pydantic validation error (message missing / blank)
    500  : Unexpected agent-level error

GET /health
    200  : { "status": "ok", "tools_loaded": 4, "tool_names": [...] }

Usage
-----
    # Development (auto-reload):
    uvicorn api:app --reload --port 8000

    # Production:
    uvicorn api:app --host 0.0.0.0 --port 8000 --workers 1
"""

from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

from agent.agent import build_agent, run_agent
from tools.registry import get_tools
from utils.logger import get_logger

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Request / Response schemas
# ---------------------------------------------------------------------------


class ChatRequest(BaseModel):
    """Payload accepted by POST /chat."""

    message: str = Field(
        ...,
        min_length=1,
        description="The user's message to send to the TravelGuide agent.",
    )
    thread_id: str | None = Field(
        default=None,
        description=(
            "Optional conversation thread identifier for multi-turn memory. "
            "If omitted, a new UUID is generated automatically."
        ),
    )

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("message must not be blank or whitespace-only.")
        return v.strip()


class ChatResponse(BaseModel):
    """Response returned by POST /chat."""

    response: str = Field(description="The agent's reply text.")
    thread_id: str = Field(
        description="Thread ID used for this turn — pass it back on the next request to maintain memory."
    )


class HealthResponse(BaseModel):
    """Response returned by GET /health."""

    status: str
    tools_loaded: int
    tool_names: list[str]


# ---------------------------------------------------------------------------
# App lifecycle — build the agent once at startup
# ---------------------------------------------------------------------------

# Module-level graph holder; populated in the lifespan handler.
_agent_graph: Any = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Build the agent graph at startup; log shutdown on exit."""
    global _agent_graph
    logger.info("TravelGuide API starting up — building agent graph …")
    _agent_graph = build_agent()
    logger.info("Agent graph ready. API is live.")
    yield
    logger.info("TravelGuide API shutting down.")


# ---------------------------------------------------------------------------
# FastAPI application
# ---------------------------------------------------------------------------

app = FastAPI(
    title="TravelGuide API",
    description=(
        "LangGraph-powered travel planning agent. "
        "Send a message to /chat and get back an itinerary, budget split, "
        "weather advisory, or permit information."
    ),
    version="2.0.0",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS — allow all origins so React localhost can call the API during dev.
# Restrict allow_origins to your production domain when going live.
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # Dev: accept all origins
    allow_credentials=True,
    allow_methods=["*"],          # GET, POST, OPTIONS, etc.
    allow_headers=["*"],          # Content-Type, Authorization, etc.
)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.get("/health", response_model=HealthResponse, tags=["Meta"])
async def health_check() -> HealthResponse:
    """Liveness check — confirms the API is up and all tools are loaded."""
    tools = get_tools()
    return HealthResponse(
        status="ok",
        tools_loaded=len(tools),
        tool_names=sorted(t.name for t in tools),
    )


@app.post("/chat", response_model=ChatResponse, tags=["Agent"])
async def chat(body: ChatRequest) -> ChatResponse:
    """
    Send a message to the TravelGuide agent and receive its reply.

    - **message**: The user's plain-text question or request.
    - **thread_id**: Optional. Reuse the same ID across turns to maintain
      conversation memory. A new UUID is created if not supplied.

    The agent has access to four tools:
    `split_squad_budget`, `check_mountain_weather`,
    `plan_day_itinerary`, `lookup_local_customs`.
    """
    if _agent_graph is None:
        # Should never happen if lifespan ran, but guard defensively.
        logger.error("Agent graph is not initialised — lifespan may have failed.")
        raise HTTPException(
            status_code=503,
            detail="Agent not ready. Please retry in a moment.",
        )

    # Assign a thread_id if the caller didn't provide one.
    thread_id = body.thread_id or str(uuid.uuid4())

    logger.info(
        "POST /chat | thread_id=%s | message=%.120s%s",
        thread_id,
        body.message,
        "…" if len(body.message) > 120 else "",
    )

    try:
        result = await run_agent(
            graph=_agent_graph,
            user_input=body.message,
            thread_id=thread_id,
        )
        agent_reply: str = result["output"]
    except Exception as exc:
        logger.error(
            "Agent error | thread_id=%s | error=%s", thread_id, str(exc)
        )
        raise HTTPException(
            status_code=500,
            detail=f"Agent encountered an error: {exc}",
        )

    logger.info(
        "POST /chat response | thread_id=%s | reply=%.120s%s",
        thread_id,
        agent_reply,
        "…" if len(agent_reply) > 120 else "",
    )

    return ChatResponse(response=agent_reply, thread_id=thread_id)

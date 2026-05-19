"""
Memory management for TravelGuide agent.

LangChain 1.3.0 migration
--------------------------
``ConversationBufferWindowMemory`` (and the entire ``langchain.memory`` module)
was removed in LangChain 1.3.0.  Multi-turn memory is now managed by the
LangGraph checkpointer system:

* ``MemorySaver`` — an in-process, in-memory checkpointer that stores the full
  message graph state per ``thread_id``.  Pass it to ``create_agent(checkpointer=)``.
* Per-turn history is automatically included when you pass the same
  ``thread_id`` in the invocation config — no manual memory key wiring needed.

The ``k=10`` window behaviour is approximated by LangGraph keeping all messages
in state; if you need explicit windowing you can add a trimmer via middleware.
"""

from langgraph.checkpoint.memory import MemorySaver


def build_checkpointer() -> MemorySaver:
    """Return an in-memory MemorySaver checkpointer for the agent graph.

    The checkpointer stores conversation state keyed by ``thread_id``, giving
    the agent full multi-turn memory within a session without any manual
    memory-key configuration.

    Returns:
        MemorySaver: ready-to-use checkpointer instance.
    """
    return MemorySaver()

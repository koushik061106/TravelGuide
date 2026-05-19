"""
main.py — TravelGuide Agent entry point.

Starts an interactive REPL loop that feeds user input into the agent
and streams the response back to the terminal.

Usage:
    python main.py
"""

import asyncio
import logging
import sys

from utils.config import settings
from utils.logger import configure_logging
from agent.agent import build_agent, run_agent


async def chat_loop() -> None:
    """Interactive REPL for the TravelGuide agent."""
    configure_logging(settings.log_level)
    logger = logging.getLogger(__name__)

    print("\n🌏  TravelGuide — AI Group Trip Planner")
    print("   Type your query below. Use Ctrl+C or type 'exit' to quit.\n")

    executor = build_agent()

    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\nGoodbye! Safe travels 🏔️")
            break

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit", "bye"}:
            print("Goodbye! Safe travels 🏔️")
            break

        try:
            result = await run_agent(executor, user_input)
            print(f"\nTravelGuide: {result['output']}\n")
        except Exception as exc:
            logger.exception("Agent encountered an error.")
            print(f"\n[Error] {exc}\n")


if __name__ == "__main__":
    asyncio.run(chat_loop())

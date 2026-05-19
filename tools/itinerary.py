"""
Itinerary tool — plan_day_itinerary.

Distributes locations across N travel days, generates per-day travel notes
and highlights from a curated NE India knowledge base, and returns a
formatted ItineraryOutput string for the agent.

Phase 2 interface contract (Architecture.md):
    tool_name        = "plan_day_itinerary"
    tool_description = "Space a list of locations across N travel days with notes and highlights."
    input_schema     = ItineraryInput
    output_schema    = ItineraryOutput
"""

from __future__ import annotations

import math

from langchain_core.tools import tool

from schemas.phase2_schemas import DayPlan, ItineraryInput, ItineraryOutput
from utils.logger import get_logger

logger = get_logger(__name__)

tool_name: str = "plan_day_itinerary"
tool_description: str = (
    "Space a list of locations across N travel days with notes and highlights."
)
input_schema = ItineraryInput
output_schema = ItineraryOutput

# ---------------------------------------------------------------------------
# Knowledge base — (travel_note, highlight) per location (lowercase keys).
# ---------------------------------------------------------------------------
_LOCATION_KB: dict[str, dict[str, str]] = {
    "tawang": {
        "note": "Allow 3–4 h drive from Bomdila over winding mountain roads.",
        "highlight": "Visit Tawang Monastery, the largest Buddhist monastery in India.",
    },
    "bum la pass": {
        "note": "Permit required; day-trip from Tawang (~37 km). Road may close in winter.",
        "highlight": "Stand at the India–China border at 15,200 ft — breathtaking panorama.",
    },
    "sela pass": {
        "note": "High-altitude pass at 13,700 ft; often snow-covered Oct–Mar.",
        "highlight": "Para Lake near the pass freezes in winter — ideal for photography.",
    },
    "bomdila": {
        "note": "Well-connected to Tezpur (~180 km, ~4 h). Gateway town.",
        "highlight": "Explore Bomdila Monastery and the apple orchards en route.",
    },
    "gangtok": {
        "note": "Capital of Sikkim; reachable by helicopter or road from Bagdogra.",
        "highlight": "Sunset view of Kanchenjunga from Tashi Viewpoint.",
    },
    "tsomgo lake": {
        "note": "~40 km from Gangtok; permit needed. Road may be blocked Dec–Feb.",
        "highlight": "Pristine glacial lake at 12,400 ft — yak rides available.",
    },
    "nathula pass": {
        "note": "Indian nationals only. Open Thu–Mon. Carry permit from Gangtok.",
        "highlight": "Historic Silk Road trade point on the Indo-China border.",
    },
    "pelling": {
        "note": "3 h from Gangtok. Base for Khangchendzonga National Park visits.",
        "highlight": "Glass skywalk with views of the Khangchendzonga range.",
    },
    "shillong": {
        "note": "Capital of Meghalaya; 100 km from Guwahati (~2.5 h via NH6).",
        "highlight": "Explore Police Bazaar and Ward's Lake in the evening.",
    },
    "cherrapunji": {
        "note": "56 km from Shillong (~1.5 h). Roads are narrow — hire a local driver.",
        "highlight": "Double Decker Living Root Bridge — a UNESCO tentative site.",
    },
    "dawki": {
        "note": "90 km from Shillong; border town with Bangladesh.",
        "highlight": "Boat ride on the crystal-clear Umngot River.",
    },
    "mawlynnong": {
        "note": "90 km from Shillong. Asia's cleanest village — strict no-litter rules.",
        "highlight": "Sky walk bamboo platform above the forest canopy.",
    },
    "mawsynram": {
        "note": "Wettest place on Earth — carry full rain gear year-round.",
        "highlight": "Mawjymbuin Cave with its stalactite shaped like a Shiva Lingam.",
    },
}

_GENERIC_NOTE = "Allow at least half a day; confirm road conditions locally."
_GENERIC_HIGHLIGHT = "Explore local markets and interact with indigenous communities."


def _get_location_info(location: str) -> tuple[str, str]:
    record = _LOCATION_KB.get(location.strip().lower(), {})
    return record.get("note", _GENERIC_NOTE), record.get("highlight", _GENERIC_HIGHLIGHT)


def _distribute_locations(locations: list[str], num_days: int) -> list[list[str]]:
    """Spread locations evenly across days."""
    days: list[list[str]] = []
    if len(locations) >= num_days:
        chunk_size = math.ceil(len(locations) / num_days)
        for i in range(num_days):
            chunk = locations[i * chunk_size : (i + 1) * chunk_size]
            if chunk:
                days.append(chunk)
        while len(days) < num_days:
            days.append([locations[-1]])
    else:
        for i in range(num_days):
            if i < len(locations):
                days.append([locations[i]])
            else:
                days.append([f"{locations[-1]} (rest/explore)"])
    return days[:num_days]


@tool(args_schema=ItineraryInput)
async def plan_day_itinerary(locations: list[str], num_days: int) -> str:
    """Space a list of locations across N travel days with notes and highlights.

    Distributes locations evenly, attaches travel notes and day highlights from
    a curated NE India knowledge base. Falls back to generic advisories for
    unknown locations. Never raises unhandled exceptions.
    """
    input_dict = {"locations": locations, "num_days": num_days}
    logger.info("Tool called: plan_day_itinerary | input=%s", input_dict)

    try:
        data = ItineraryInput(locations=locations, num_days=num_days)
        day_groups = _distribute_locations(data.locations, data.num_days)

        daily_plan: list[DayPlan] = []
        for day_num, day_locs in enumerate(day_groups, start=1):
            notes, highlights = [], []
            for loc in day_locs:
                note, highlight = _get_location_info(loc)
                notes.append(f"{loc}: {note}")
                highlights.append(highlight)
            daily_plan.append(
                DayPlan(
                    day=day_num,
                    locations=day_locs,
                    travel_note=" | ".join(notes),
                    highlight=highlights[0],
                )
            )

        first, last = data.locations[0], data.locations[-1]
        title = (
            f"{first} → {last} {data.num_days}-Day Circuit"
            if first != last
            else f"{first} {data.num_days}-Day Explorer"
        )

        result = ItineraryOutput(
            trip_title=title,
            total_days=data.num_days,
            total_locations=len(data.locations),
            daily_plan=daily_plan,
            general_tips=(
                "Always carry valid ID and region-specific permits. "
                "Book accommodation in advance for peak season (Oct–Apr). "
                "Hire local guides for border areas."
            ),
        )

        logger.info(
            "Tool result: plan_day_itinerary | title=%s | days=%d",
            result.trip_title,
            result.total_days,
        )

        lines = [
            f"🗺️  **{result.trip_title}** "
            f"({result.total_days} days, {result.total_locations} locations)\n"
        ]
        for day in result.daily_plan:
            lines.append(f"**Day {day.day}:** {', '.join(day.locations)}")
            lines.append(f"  📍 Note    : {day.travel_note}")
            lines.append(f"  ⭐ Highlight: {day.highlight}\n")
        lines.append(f"💡 Tips: {result.general_tips}")
        return "\n".join(lines)

    except ValueError as exc:
        logger.error("Tool failed: %s | error=%s", tool_name, str(exc))
        return f"Itinerary planning error: {exc}"
    except Exception as exc:
        logger.error("Tool failed: %s | error=%s", tool_name, str(exc))
        return f"Unexpected error in plan_day_itinerary: {exc}"

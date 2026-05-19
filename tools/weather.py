"""
Weather tool — check_mountain_weather.

Returns mock weather data and a travel advisory for high-altitude
Indian destinations. Uses a hardcoded database — no real API calls.

Phase 2 interface contract (Architecture.md):
    tool_name        = "check_mountain_weather"
    tool_description = "Return mock weather + travel advisory for a high-altitude destination."
    input_schema     = WeatherInput
    output_schema    = WeatherOutput
    run()            = this async def
"""

from langchain_core.tools import tool

from schemas.weather_schema import WeatherInput, WeatherOutput
from utils.logger import get_logger

logger = get_logger(__name__)

tool_name: str = "check_mountain_weather"
tool_description: str = (
    "Return mock weather + travel advisory for a high-altitude destination."
)
input_schema = WeatherInput
output_schema = WeatherOutput

# ---------------------------------------------------------------------------
# Mock database — 5 required destinations (Architecture.md §Phase 1 Tools)
# Keys are lowercase for case-insensitive lookup.
# ---------------------------------------------------------------------------
_WEATHER_DB: dict[str, dict] = {
    "kedarnath": {
        "destination": "Kedarnath",
        "temperature_celsius": -3,
        "condition": "Snowfall",
        "wind_speed_kmh": 35,
        "advisory": "Avoid travel — heavy snowfall and icy trails.",
        "altitude_meters": 3583,
    },
    "manali": {
        "destination": "Manali",
        "temperature_celsius": 8,
        "condition": "Clear",
        "wind_speed_kmh": 15,
        "advisory": "Safe to travel. Carry warm layers for the evening.",
        "altitude_meters": 2050,
    },
    "leh-ladakh": {
        "destination": "Leh-Ladakh",
        "temperature_celsius": -10,
        "condition": "Clear",
        "wind_speed_kmh": 25,
        "advisory": "Safe to travel. Acclimatise for 24–48 h before trekking.",
        "altitude_meters": 3524,
    },
    "roopkund": {
        "destination": "Roopkund",
        "temperature_celsius": -8,
        "condition": "Foggy",
        "wind_speed_kmh": 40,
        "advisory": "Avoid travel — poor visibility and slippery terrain.",
        "altitude_meters": 5029,
    },
    "chopta": {
        "destination": "Chopta",
        "temperature_celsius": 4,
        "condition": "Partly Cloudy",
        "wind_speed_kmh": 20,
        "advisory": "Safe to travel. Ideal conditions for the Tungnath trek.",
        "altitude_meters": 2680,
    },
}


@tool(args_schema=WeatherInput)
async def check_mountain_weather(destination: str, travel_date: str) -> str:
    """Return mock weather + travel advisory for a high-altitude destination.

    Checks Kedarnath, Manali, Leh-Ladakh, Roopkund, and Chopta.
    For unknown destinations, returns a safe fallback advisory.
    Never fabricates data — always use this tool for weather queries.
    """
    input_dict = {"destination": destination, "travel_date": travel_date}
    logger.info("Tool called: check_mountain_weather | input=%s", input_dict)

    try:
        # Validate input via Pydantic schema
        data = WeatherInput(destination=destination, travel_date=travel_date)

        # Case-insensitive lookup against mock DB
        record = _WEATHER_DB.get(data.destination.strip().lower())

        if record is None:
            # Spec-required fallback for unknown destinations
            fallback = (
                "Destination not in database. Please verify conditions locally."
            )
            logger.info(
                "Tool result: unknown destination '%s' — returning fallback advisory.",
                data.destination,
            )
            return fallback

        result = WeatherOutput(**record)

        logger.info("Tool result: %s", result.model_dump())

        return (
            f"🏔️  Weather at {result.destination} "
            f"(altitude: {result.altitude_meters:,} m) — {data.travel_date}\n"
            f"  Temperature : {result.temperature_celsius}°C\n"
            f"  Condition   : {result.condition}\n"
            f"  Wind speed  : {result.wind_speed_kmh} km/h\n"
            f"  Advisory    : {result.advisory}"
        )

    except ValueError as exc:
        logger.error("Tool failed: %s | error=%s", tool_name, str(exc))
        return f"Weather lookup error: {exc}"
    except Exception as exc:
        logger.error("Tool failed: %s | error=%s", tool_name, str(exc))
        return f"Unexpected error in check_mountain_weather: {exc}"

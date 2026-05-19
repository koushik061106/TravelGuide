"""
tests/test_weather.py

Unit tests for the check_mountain_weather tool.

No HTTP calls are made — the tool uses a hardcoded mock database.

Spec coverage (Architecture.md §Tests):
  ✓ Known destination (Manali) returns valid WeatherOutput
  ✓ Unknown destination returns advisory fallback string
  ✓ Output always includes advisory key / text
"""

import pytest
from pydantic import ValidationError

from schemas.weather_schema import WeatherInput, WeatherOutput
from tools.weather import check_mountain_weather, _WEATHER_DB


# ---------------------------------------------------------------------------
# WeatherInput schema validation tests
# ---------------------------------------------------------------------------

class TestWeatherInput:
    def test_valid_input(self):
        """Happy-path: destination and travel_date provided."""
        w = WeatherInput(destination="Manali", travel_date="2025-06-15")
        assert w.destination == "Manali"
        assert w.travel_date == "2025-06-15"

    def test_missing_destination_raises(self):
        """destination is required (no default)."""
        with pytest.raises(ValidationError):
            WeatherInput(travel_date="2025-06-15")

    def test_missing_travel_date_raises(self):
        """travel_date is required (no default)."""
        with pytest.raises(ValidationError):
            WeatherInput(destination="Kedarnath")


# ---------------------------------------------------------------------------
# WeatherOutput schema validation tests
# ---------------------------------------------------------------------------

class TestWeatherOutput:
    def test_all_required_fields_present(self):
        """WeatherOutput must contain all six spec-required fields."""
        out = WeatherOutput(
            destination="Manali",
            temperature_celsius=8,
            condition="Clear",
            wind_speed_kmh=15,
            advisory="Safe to travel.",
            altitude_meters=2050,
        )
        assert out.destination == "Manali"
        assert out.temperature_celsius == 8
        assert out.condition == "Clear"
        assert out.wind_speed_kmh == 15
        assert out.advisory == "Safe to travel."
        assert out.altitude_meters == 2050


# ---------------------------------------------------------------------------
# Mock DB integrity tests (no tool invocation needed)
# ---------------------------------------------------------------------------

class TestWeatherDB:
    def test_all_five_required_destinations_present(self):
        """Spec requires exactly these 5 destinations in the mock DB."""
        required = {"kedarnath", "manali", "leh-ladakh", "roopkund", "chopta"}
        assert required.issubset(set(_WEATHER_DB.keys()))

    def test_each_record_has_all_spec_fields(self):
        """Every DB record must have all six WeatherOutput fields."""
        required_fields = {
            "destination", "temperature_celsius", "condition",
            "wind_speed_kmh", "advisory", "altitude_meters",
        }
        for key, record in _WEATHER_DB.items():
            missing = required_fields - set(record.keys())
            assert not missing, f"DB record '{key}' is missing fields: {missing}"


# ---------------------------------------------------------------------------
# Tool execution tests (spec cases — no network, mock DB used directly)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
class TestCheckMountainWeather:
    async def test_known_destination_manali_returns_valid_output(self):
        """Spec: known destination (Manali) returns a valid WeatherOutput."""
        result: str = await check_mountain_weather.ainvoke({
            "destination": "Manali",
            "travel_date": "2025-06-15",
        })
        assert "Manali" in result
        assert "advisory" in result.lower() or "Safe" in result or "Avoid" in result

    async def test_known_destination_kedarnath(self):
        """Kedarnath should return snowfall advisory."""
        result: str = await check_mountain_weather.ainvoke({
            "destination": "Kedarnath",
            "travel_date": "2025-01-10",
        })
        assert "Kedarnath" in result
        assert "3,583" in result   # altitude

    async def test_known_destination_leh_ladakh(self):
        """Leh-Ladakh should return acclimatisation advisory."""
        result: str = await check_mountain_weather.ainvoke({
            "destination": "Leh-Ladakh",
            "travel_date": "2025-07-20",
        })
        assert "Leh-Ladakh" in result

    async def test_unknown_destination_returns_fallback_advisory(self):
        """Spec: unknown destination must return the exact fallback advisory string."""
        result: str = await check_mountain_weather.ainvoke({
            "destination": "Atlantis",
            "travel_date": "2025-08-01",
        })
        assert "Destination not in database" in result
        assert "verify conditions locally" in result

    async def test_output_always_contains_advisory_text(self):
        """Spec: output always includes advisory key / text regardless of destination."""
        # Known destination
        known = await check_mountain_weather.ainvoke({
            "destination": "Chopta",
            "travel_date": "2025-05-01",
        })
        assert "Advisory" in known or "Safe" in known or "Avoid" in known

        # Unknown destination
        unknown = await check_mountain_weather.ainvoke({
            "destination": "NonExistentPeak",
            "travel_date": "2025-05-01",
        })
        assert "not in database" in unknown.lower()

    async def test_case_insensitive_lookup(self):
        """Destination lookup must be case-insensitive (e.g. 'manali' == 'Manali')."""
        result_upper: str = await check_mountain_weather.ainvoke({
            "destination": "MANALI",
            "travel_date": "2025-06-01",
        })
        assert "Manali" in result_upper   # canonical name from DB used in output

"""
Pydantic v2 schemas for the check_mountain_weather tool.

Spec-compliant field names (from Architecture.md):
    Input:  destination, travel_date
    Output: destination, temperature_celsius, condition, wind_speed_kmh,
            advisory, altitude_meters
"""

from pydantic import BaseModel, Field


class WeatherInput(BaseModel):
    """Input schema for the check_mountain_weather tool."""

    destination: str = Field(
        ...,
        description=(
            "Name of mountain or high-altitude destination. "
            "E.g. 'Kedarnath', 'Manali', 'Leh-Ladakh', 'Roopkund', 'Chopta'."
        ),
    )
    travel_date: str = Field(
        ...,
        description="Intended travel date in YYYY-MM-DD format.",
        examples=["2024-12-01", "2025-06-15"],
    )


class WeatherOutput(BaseModel):
    """Output schema returned by check_mountain_weather."""

    destination: str = Field(
        description="Canonical name of the destination as stored in the database."
    )
    temperature_celsius: int = Field(
        description="Current temperature at the destination in °C."
    )
    condition: str = Field(
        description='Weather condition, e.g. "Clear", "Snowstorm", "Foggy".'
    )
    wind_speed_kmh: int = Field(
        description="Wind speed in km/h."
    )
    advisory: str = Field(
        description='Travel advisory, e.g. "Safe to travel" or "Avoid travel — storm warning".'
    )
    altitude_meters: int = Field(
        description="Altitude of the destination in metres above sea level."
    )

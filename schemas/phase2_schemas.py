"""
Pydantic v2 schemas for Phase 2 tools.

Tools covered:
    plan_day_itinerary  — input: locations (list[str]), num_days (int)
                          output: structured daily plan (list[DayPlan])
    lookup_local_customs — input: region (str), query (str)
                           output: permit/regulation info (CustomsRecord)

All schemas use strict Field(...) definitions and model-level validators
to keep the agent's input surface safe and well-typed.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, Field, field_validator, model_validator


# ---------------------------------------------------------------------------
# plan_day_itinerary schemas
# ---------------------------------------------------------------------------


class DayPlan(BaseModel):
    """A single day's structured itinerary entry."""

    day: int = Field(..., ge=1, description="Day number in the itinerary (1-indexed).")
    locations: list[str] = Field(
        ...,
        min_length=1,
        description="Ordered list of locations to visit on this day.",
    )
    travel_note: str = Field(
        ...,
        description=(
            "Brief advisory covering travel time, distance, or road conditions "
            "between locations on this day."
        ),
    )
    highlight: str = Field(
        ...,
        description="One standout activity or sight recommended for the day.",
    )


class ItineraryInput(BaseModel):
    """Input schema for the plan_day_itinerary tool."""

    locations: Annotated[
        list[str],
        Field(
            ...,
            min_length=1,
            description=(
                "Ordered list of places/destinations to include in the trip. "
                "E.g. ['Tawang', 'Bum La Pass', 'Sela Pass']."
            ),
        ),
    ]
    num_days: int = Field(
        ...,
        ge=1,
        le=30,
        description="Total number of days available for the trip (1–30).",
    )

    @field_validator("locations")
    @classmethod
    def locations_must_be_non_empty_strings(cls, v: list[str]) -> list[str]:
        """Strip whitespace and reject any empty location strings."""
        cleaned = [loc.strip() for loc in v]
        if any(loc == "" for loc in cleaned):
            raise ValueError("Each location must be a non-empty string.")
        return cleaned

    @model_validator(mode="after")
    def num_days_at_least_one_per_location(self) -> "ItineraryInput":
        """Warn if num_days < number of locations — tool will still try to pack them."""
        # We allow it but cap the concern — no hard error, just a note in the tool.
        return self


class ItineraryOutput(BaseModel):
    """Output schema returned by plan_day_itinerary."""

    trip_title: str = Field(
        description="Auto-generated title summarising the trip, e.g. 'Tawang 3-Day Circuit'."
    )
    total_days: int = Field(description="Total number of days in the plan.")
    total_locations: int = Field(
        description="Total number of unique locations included across all days."
    )
    daily_plan: list[DayPlan] = Field(
        description="Ordered list of DayPlan entries, one per travel day."
    )
    general_tips: str = Field(
        description="2–3 sentence general travel tips applicable to the whole trip."
    )


# ---------------------------------------------------------------------------
# lookup_local_customs schemas
# ---------------------------------------------------------------------------


_SUPPORTED_REGIONS: frozenset[str] = frozenset({"tawang", "sikkim", "meghalaya"})


class CustomsInput(BaseModel):
    """Input schema for the lookup_local_customs tool."""

    region: str = Field(
        ...,
        description=(
            "Name of the Indian state/region to query. "
            "Supported: 'Tawang', 'Sikkim', 'Meghalaya'."
        ),
    )
    query: str = Field(
        ...,
        min_length=3,
        description=(
            "Free-text question about permits, regulations, or local customs. "
            "E.g. 'Do I need an Inner Line Permit?'"
        ),
    )

    @field_validator("region")
    @classmethod
    def region_must_be_supported(cls, v: str) -> str:
        """Normalise case and reject unsupported regions early."""
        normalised = v.strip().lower()
        if normalised not in _SUPPORTED_REGIONS:
            raise ValueError(
                f"Region '{v}' is not in the customs database. "
                f"Supported regions: Tawang, Sikkim, Meghalaya."
            )
        return normalised  # Store as lowercase key for DB lookups.

    @field_validator("query")
    @classmethod
    def query_must_not_be_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Query must not be blank.")
        return v.strip()


class PermitRule(BaseModel):
    """An individual permit or regulatory rule record."""

    rule_id: str = Field(description="Unique identifier for this rule, e.g. 'TAW-001'.")
    category: str = Field(
        description="Category tag, e.g. 'Permit', 'Photography', 'Camping'."
    )
    description: str = Field(description="Full human-readable description of the rule.")
    applies_to: str = Field(
        description="Who this rule applies to, e.g. 'Indian nationals', 'Foreign tourists'."
    )
    validity_days: int | None = Field(
        default=None,
        description="Number of days the permit is valid, or null if not applicable.",
    )
    issuing_authority: str = Field(
        description="Authority that issues the permit or enforces the rule."
    )


class CustomsOutput(BaseModel):
    """Output schema returned by lookup_local_customs."""

    region: str = Field(description="Canonical name of the queried region.")
    query_echo: str = Field(description="The original user query, echoed for context.")
    matched_rules: list[PermitRule] = Field(
        description=(
            "List of rules from the mock RAG database that are relevant to the query. "
            "Empty list if no match found."
        )
    )
    summary: str = Field(
        description=(
            "1–3 sentence plain-English summary answering the user's query, "
            "synthesised from matched_rules."
        )
    )
    source_note: str = Field(
        default="This is mock data for demonstration purposes. Always verify with official authorities.",
        description="Disclaimer note about the data source.",
    )

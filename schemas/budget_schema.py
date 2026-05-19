"""
Pydantic v2 schemas for the split_squad_budget tool.

Spec-compliant field names (from Architecture.md):
    Input:  total_cost, transport_fee, num_people, currency
    Output: per_person_cost, total_after_transport, currency, summary
"""

from pydantic import BaseModel, Field, model_validator


class BudgetInput(BaseModel):
    """Input schema for the split_squad_budget tool."""

    total_cost: float = Field(
        ...,
        gt=0,
        description="Total trip cost in INR or USD.",
    )
    transport_fee: float = Field(
        ...,
        ge=0,
        description="Fixed transport cost to deduct first.",
    )
    num_people: int = Field(
        ...,
        ge=1,
        le=50,
        description="Number of people splitting the cost (1–50).",
    )
    currency: str = Field(
        default="INR",
        description="Currency symbol, e.g. INR, USD.",
    )

    @model_validator(mode="after")
    def transport_must_be_less_than_total(self) -> "BudgetInput":
        """Raise ValueError if transport_fee >= total_cost."""
        if self.transport_fee >= self.total_cost:
            raise ValueError(
                f"transport_fee ({self.transport_fee}) must be less than "
                f"total_cost ({self.total_cost})."
            )
        return self


class BudgetOutput(BaseModel):
    """Output schema returned by split_squad_budget."""

    per_person_cost: float = Field(
        description="Cost per person rounded to 2 decimal places."
    )
    total_after_transport: float = Field(
        description="Total cost after deducting transport_fee."
    )
    currency: str = Field(
        description="Currency symbol used in this calculation."
    )
    summary: str = Field(
        description="Human-readable sentence summarising the split."
    )

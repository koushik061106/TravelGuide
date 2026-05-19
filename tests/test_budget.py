"""
tests/test_budget.py

Unit tests for the split_squad_budget tool.

Spec coverage (Architecture.md §Tests):
  ✓ Normal split: 10000 total, 2000 transport, 4 people → 2000.0 per person
  ✓ USD currency label appears in summary
  ✓ transport_fee >= total_cost raises ValueError
  ✓ num_people = 0 raises ValueError (caught by Pydantic ge=1 constraint)
"""

import pytest
from pydantic import ValidationError

from schemas.budget_schema import BudgetInput, BudgetOutput
from tools.budget import split_squad_budget


# ---------------------------------------------------------------------------
# BudgetInput schema validation tests
# ---------------------------------------------------------------------------

class TestBudgetInput:
    def test_valid_input(self):
        """Happy-path: all fields present and valid."""
        b = BudgetInput(
            total_cost=50_000,
            transport_fee=5_000,
            num_people=5,
            currency="INR",
        )
        assert b.total_cost == 50_000
        assert b.num_people == 5
        assert b.currency == "INR"

    def test_currency_defaults_to_inr(self):
        """currency field defaults to 'INR' when omitted."""
        b = BudgetInput(total_cost=10_000, transport_fee=1_000, num_people=4)
        assert b.currency == "INR"

    def test_num_people_zero_raises(self):
        """num_people < 1 must be rejected by Pydantic (ge=1 constraint)."""
        with pytest.raises(ValidationError):
            BudgetInput(total_cost=10_000, transport_fee=1_000, num_people=0)

    def test_num_people_above_limit_raises(self):
        """num_people > 50 must be rejected by Pydantic (le=50 constraint)."""
        with pytest.raises(ValidationError):
            BudgetInput(total_cost=10_000, transport_fee=1_000, num_people=51)

    def test_transport_fee_equal_to_total_raises(self):
        """transport_fee == total_cost must fail the model_validator."""
        with pytest.raises(ValidationError, match="must be less than"):
            BudgetInput(total_cost=5_000, transport_fee=5_000, num_people=3)

    def test_transport_fee_greater_than_total_raises(self):
        """transport_fee > total_cost must fail the model_validator."""
        with pytest.raises(ValidationError, match="must be less than"):
            BudgetInput(total_cost=3_000, transport_fee=5_000, num_people=3)


# ---------------------------------------------------------------------------
# Tool execution tests (spec cases)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
class TestSplitSquadBudget:
    async def test_normal_split_spec_case(self):
        """Spec: 10000 total, 2000 transport, 4 people → 2000.0 per person."""
        result: str = await split_squad_budget.ainvoke({
            "total_cost": 10_000,
            "transport_fee": 2_000,
            "num_people": 4,
            "currency": "INR",
        })
        # total_after_transport = 8000; per_person = 2000.0
        assert "2,000.00" in result
        assert "INR" in result

    async def test_usd_currency_in_summary(self):
        """Spec: USD currency label must appear in the summary string."""
        result: str = await split_squad_budget.ainvoke({
            "total_cost": 1_200,
            "transport_fee": 200,
            "num_people": 5,
            "currency": "USD",
        })
        assert "USD" in result

    async def test_transport_fee_gte_total_raises_validation_error(self):
        """transport_fee >= total_cost → Pydantic ValidationError raised by LangChain
        before the tool body runs (args_schema is validated at the @tool boundary)."""
        with pytest.raises(ValidationError, match="must be less than"):
            await split_squad_budget.ainvoke({
                "total_cost": 5_000,
                "transport_fee": 5_000,
                "num_people": 3,
                "currency": "INR",
            })

    async def test_num_people_zero_raises_validation_error(self):
        """num_people = 0 → Pydantic ValidationError raised by LangChain
        before the tool body runs (ge=1 constraint enforced at @tool boundary)."""
        with pytest.raises(ValidationError):
            await split_squad_budget.ainvoke({
                "total_cost": 10_000,
                "transport_fee": 1_000,
                "num_people": 0,
                "currency": "INR",
            })

    async def test_single_person(self):
        """Edge case: one person gets the full amount after transport deduction."""
        result: str = await split_squad_budget.ainvoke({
            "total_cost": 10_000,
            "transport_fee": 2_000,
            "num_people": 1,
            "currency": "INR",
        })
        assert "8,000.00" in result

    async def test_per_person_rounded_to_two_decimals(self):
        """Result must be rounded to exactly 2 decimal places."""
        # 10000 - 1000 = 9000 / 3 = 3000.00 (clean division)
        result: str = await split_squad_budget.ainvoke({
            "total_cost": 10_000,
            "transport_fee": 1_000,
            "num_people": 3,
            "currency": "INR",
        })
        assert "3,000.00" in result

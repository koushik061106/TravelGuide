"""
Budget tool — split_squad_budget.

Splits the total trip cost equally across all group members after
deducting a fixed transport fee.

Phase 2 interface contract (Architecture.md):
    tool_name        = "split_squad_budget"
    tool_description = "Split total trip cost equally after deducting fixed transport fees."
    input_schema     = BudgetInput
    output_schema    = BudgetOutput
    run()            = this async def
"""

from langchain_core.tools import tool

from schemas.budget_schema import BudgetInput, BudgetOutput
from utils.logger import get_logger

logger = get_logger(__name__)

tool_name: str = "split_squad_budget"
tool_description: str = "Split total trip cost equally after deducting fixed transport fees."
input_schema = BudgetInput
output_schema = BudgetOutput


@tool(args_schema=BudgetInput)
async def split_squad_budget(
    total_cost: float,
    transport_fee: float,
    num_people: int,
    currency: str = "INR",
) -> str:
    """Split total trip cost equally after deducting fixed transport fees.

    Raises ValueError (caught below) if transport_fee >= total_cost or num_people < 1.
    Returns a human-readable cost breakdown string. Never raises unhandled exceptions.
    """
    input_dict = {
        "total_cost": total_cost,
        "transport_fee": transport_fee,
        "num_people": num_people,
        "currency": currency,
    }
    logger.info("Tool called: split_squad_budget | input=%s", input_dict)

    try:
        # BudgetInput validator raises ValueError if transport_fee >= total_cost
        data = BudgetInput(
            total_cost=total_cost,
            transport_fee=transport_fee,
            num_people=num_people,
            currency=currency,
        )

        total_after_transport: float = round(data.total_cost - data.transport_fee, 2)
        per_person_cost: float = round(total_after_transport / data.num_people, 2)

        result = BudgetOutput(
            per_person_cost=per_person_cost,
            total_after_transport=total_after_transport,
            currency=data.currency,
            summary=(
                f"Each of the {data.num_people} people owes "
                f"{data.currency} {per_person_cost:,.2f} "
                f"(total {data.currency} {total_after_transport:,.2f} after "
                f"deducting {data.currency} {data.transport_fee:,.2f} transport fee)."
            ),
        )

        logger.info("Tool result: %s", result.model_dump())
        return result.summary

    except ValueError as exc:
        logger.error("Tool failed: %s | error=%s", tool_name, str(exc))
        return f"Budget calculation error: {exc}"
    except Exception as exc:
        logger.error("Tool failed: %s | error=%s", tool_name, str(exc))
        return f"Unexpected error in split_squad_budget: {exc}"

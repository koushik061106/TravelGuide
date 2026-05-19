"""
Customs tool — lookup_local_customs.

Acts as a mock RAG database containing permit rules and local regulations
for Tawang (Arunachal Pradesh), Sikkim, and Meghalaya.

A simple keyword-scoring retrieval ranks relevant rules against the user's
free-text query, mimicking a semantic search without any vector store.

Phase 2 interface contract (Architecture.md):
    tool_name        = "lookup_local_customs"
    tool_description = "Look up permit rules and local regulations for Tawang, Sikkim, or Meghalaya."
    input_schema     = CustomsInput
    output_schema    = CustomsOutput
"""

from __future__ import annotations

from langchain_core.tools import tool

from schemas.phase2_schemas import CustomsInput, CustomsOutput, PermitRule
from utils.logger import get_logger

logger = get_logger(__name__)

tool_name: str = "lookup_local_customs"
tool_description: str = (
    "Look up permit rules and local regulations for Tawang, Sikkim, or Meghalaya."
)
input_schema = CustomsInput
output_schema = CustomsOutput

# ---------------------------------------------------------------------------
# Mock RAG database — keyed by region (lowercase).
# Each entry is a list of PermitRule-compatible dicts.
# ---------------------------------------------------------------------------
_CUSTOMS_DB: dict[str, list[dict]] = {
    "tawang": [
        {
            "rule_id": "TAW-001",
            "category": "Permit",
            "description": (
                "All Indian nationals visiting Tawang and other protected areas of Arunachal Pradesh "
                "must carry an Inner Line Permit (ILP). The ILP can be obtained online via the "
                "Arunachal Pradesh government portal or at designated offices in Guwahati, Kolkata, "
                "New Delhi, and Shillong."
            ),
            "applies_to": "Indian nationals",
            "validity_days": 30,
            "issuing_authority": "Government of Arunachal Pradesh",
        },
        {
            "rule_id": "TAW-002",
            "category": "Permit",
            "description": (
                "Foreign nationals are NOT permitted to visit Tawang or any Inner Line Reserve area "
                "in Arunachal Pradesh without a Protected Area Permit (PAP). PAPs are issued by the "
                "Ministry of Home Affairs, Government of India, and require group travel of at least "
                "2 persons with a registered travel agency."
            ),
            "applies_to": "Foreign tourists",
            "validity_days": 30,
            "issuing_authority": "Ministry of Home Affairs, Government of India",
        },
        {
            "rule_id": "TAW-003",
            "category": "Border Area",
            "description": (
                "Bum La Pass (India–China border) is a restricted area accessible only to Indian "
                "nationals with a valid ILP AND a separate border area permit issued by the Indian "
                "Army through local tour operators in Tawang. Day visits only; overnight stay is prohibited."
            ),
            "applies_to": "Indian nationals only",
            "validity_days": 1,
            "issuing_authority": "Indian Army / Local Tour Operators in Tawang",
        },
        {
            "rule_id": "TAW-004",
            "category": "Photography",
            "description": (
                "Photography is strictly prohibited within 500 m of military installations, "
                "border posts, and bridges on the Indo-China border. Violation may result in "
                "confiscation of equipment and detention."
            ),
            "applies_to": "All visitors",
            "validity_days": None,
            "issuing_authority": "Indian Army",
        },
        {
            "rule_id": "TAW-005",
            "category": "Camping",
            "description": (
                "Wild camping is restricted within 10 km of the Line of Actual Control (LAC). "
                "Designated campsites in Tawang town are available and require prior booking "
                "through registered operators."
            ),
            "applies_to": "All visitors",
            "validity_days": None,
            "issuing_authority": "District Administration, Tawang",
        },
    ],
    "sikkim": [
        {
            "rule_id": "SKM-001",
            "category": "Permit",
            "description": (
                "Foreign nationals require a Restricted Area Permit (RAP) to enter Sikkim. "
                "Indian nationals do NOT need a separate permit for Gangtok and most of Sikkim, "
                "but require a Protected Area Permit for North Sikkim, Nathula, and border zones."
            ),
            "applies_to": "Foreign nationals (RAP); Indian nationals (PAP for restricted zones)",
            "validity_days": 30,
            "issuing_authority": "Government of Sikkim / Ministry of Home Affairs",
        },
        {
            "rule_id": "SKM-002",
            "category": "Permit",
            "description": (
                "Nathula Pass is open Thursday–Monday only. A special Nathula permit must be "
                "obtained from travel agencies in Gangtok. Only Indian nationals are allowed; "
                "foreign tourists are not permitted at Nathula."
            ),
            "applies_to": "Indian nationals only",
            "validity_days": 1,
            "issuing_authority": "District Collector, East Sikkim",
        },
        {
            "rule_id": "SKM-003",
            "category": "Permit",
            "description": (
                "Tsomgo Lake requires a special permit for all visitors. This is typically "
                "arranged by registered taxi/tour operators in Gangtok. Entry after 3 PM is "
                "restricted; visitors must return to Gangtok before sunset."
            ),
            "applies_to": "All visitors",
            "validity_days": 1,
            "issuing_authority": "District Administration, East Sikkim",
        },
        {
            "rule_id": "SKM-004",
            "category": "Environment",
            "description": (
                "Plastic bags below 40 microns are banned in Sikkim. Single-use plastic is "
                "prohibited in many trekking areas. Violators may be fined up to INR 5,000."
            ),
            "applies_to": "All visitors",
            "validity_days": None,
            "issuing_authority": "Government of Sikkim — Environment Dept.",
        },
        {
            "rule_id": "SKM-005",
            "category": "Trekking",
            "description": (
                "All trekking routes above 5,000 m in Sikkim require a trekking permit from the "
                "Tourism & Civil Aviation Department. Solo trekking in restricted zones is not allowed; "
                "a certified guide must accompany groups."
            ),
            "applies_to": "All trekkers",
            "validity_days": 15,
            "issuing_authority": "Tourism & Civil Aviation Dept., Government of Sikkim",
        },
    ],
    "meghalaya": [
        {
            "rule_id": "MEG-001",
            "category": "Entry",
            "description": (
                "No Inner Line Permit is required for Meghalaya. Indian and foreign nationals "
                "can enter freely. However, a valid government-issued ID must be carried at all times "
                "and shown at police check-posts, especially near the Bangladesh border (Dawki)."
            ),
            "applies_to": "All visitors",
            "validity_days": None,
            "issuing_authority": "N/A — open state",
        },
        {
            "rule_id": "MEG-002",
            "category": "Border Area",
            "description": (
                "Dawki is a border town adjacent to Bangladesh. Visitors must register at the "
                "check-post before proceeding to the Umngot River ghat. Photography of border "
                "infrastructure and the Land Port is prohibited."
            ),
            "applies_to": "All visitors",
            "validity_days": None,
            "issuing_authority": "BSF / District Administration, West Jaintia Hills",
        },
        {
            "rule_id": "MEG-003",
            "category": "Environment",
            "description": (
                "Mawlynnong, declared Asia's cleanest village, has a strict community-enforced "
                "no-litter and no-plastic rule. Visitors must deposit all waste in designated bins. "
                "Smoking and alcohol consumption in public areas is prohibited in the village."
            ),
            "applies_to": "All visitors",
            "validity_days": None,
            "issuing_authority": "Village Community Council, Mawlynnong",
        },
        {
            "rule_id": "MEG-004",
            "category": "Caves",
            "description": (
                "Exploration of caves (e.g., Mawsmai, Mawjymbuin) requires entry tickets purchased "
                "at the site. Organised spelunking expeditions in remote caves (Krem Liat Prah, "
                "Krem Um Im-Labit) need prior approval from the Meghalaya Adventure Association "
                "and must be accompanied by a certified guide."
            ),
            "applies_to": "All visitors; guided tours mandatory for remote caves",
            "validity_days": None,
            "issuing_authority": "Meghalaya Adventure Association / Tourism Dept.",
        },
        {
            "rule_id": "MEG-005",
            "category": "Trekking",
            "description": (
                "Trekking to Living Root Bridges in remote villages (e.g., Nongriat double-decker) "
                "does not require a formal permit but visitors must pay an entry fee to the village "
                "council. Homestays are the preferred accommodation — book in advance during Oct–Apr."
            ),
            "applies_to": "All visitors",
            "validity_days": None,
            "issuing_authority": "Local Village Council",
        },
    ],
}


def _keyword_score(rule: dict, query: str) -> int:
    """Return a simple keyword overlap count between the query and rule text."""
    query_tokens = set(query.lower().split())
    combined_text = (
        f"{rule['category']} {rule['description']} {rule['applies_to']}"
    ).lower()
    return sum(1 for token in query_tokens if token in combined_text)


def _retrieve_rules(region_key: str, query: str, top_k: int = 3) -> list[dict]:
    """Score all rules for the region and return the top-k matches."""
    rules = _CUSTOMS_DB.get(region_key, [])
    scored = [(r, _keyword_score(r, query)) for r in rules]
    scored.sort(key=lambda x: x[1], reverse=True)
    # Return rules with at least 1 keyword hit, or top 2 if nothing matches
    matched = [r for r, score in scored if score > 0]
    return (matched[:top_k] if matched else [r for r, _ in scored[:2]])


def _build_summary(region: str, rules: list[PermitRule], query: str) -> str:
    """Synthesise a plain-English summary from the matched rules."""
    if not rules:
        return (
            f"No specific regulations were found in the database for your query about {region}. "
            "Please verify requirements with local authorities before travel."
        )
    categories = list({r.category for r in rules})
    ids = ", ".join(r.rule_id for r in rules)
    return (
        f"For {region}, the most relevant rules matching your query cover: "
        f"{', '.join(categories)} (see rules {ids}). "
        f"Key point: {rules[0].description[:180]}{'...' if len(rules[0].description) > 180 else ''} "
        f"Always confirm current requirements with the issuing authority before travel."
    )


@tool(args_schema=CustomsInput)
async def lookup_local_customs(region: str, query: str) -> str:
    """Look up permit rules and local regulations for Tawang, Sikkim, or Meghalaya.

    Queries a mock RAG database using keyword scoring to surface the most relevant
    permit rules and regulations. Returns a structured summary with rule details.
    Never raises unhandled exceptions — always returns a string.
    """
    input_dict = {"region": region, "query": query}
    logger.info("Tool called: lookup_local_customs | input=%s", input_dict)

    try:
        data = CustomsInput(region=region, query=query)

        # data.region is normalised to lowercase by the validator
        raw_rules = _retrieve_rules(data.region, data.query)
        matched_rules = [PermitRule(**r) for r in raw_rules]

        canonical_name = data.region.title()  # e.g. "tawang" → "Tawang"

        result = CustomsOutput(
            region=canonical_name,
            query_echo=data.query,
            matched_rules=matched_rules,
            summary=_build_summary(canonical_name, matched_rules, data.query),
        )

        logger.info(
            "Tool result: lookup_local_customs | region=%s | rules_matched=%d",
            result.region,
            len(result.matched_rules),
        )

        lines = [
            f"📋 **Local Customs & Permits — {result.region}**",
            f"   Query: \"{result.query_echo}\"\n",
        ]
        for rule in result.matched_rules:
            validity = (
                f"{rule.validity_days} days" if rule.validity_days else "Ongoing / N/A"
            )
            lines.append(f"🔖 [{rule.rule_id}] **{rule.category}**")
            lines.append(f"   {rule.description}")
            lines.append(f"   Applies to : {rule.applies_to}")
            lines.append(f"   Validity   : {validity}")
            lines.append(f"   Authority  : {rule.issuing_authority}\n")

        lines.append(f"📝 **Summary:** {result.summary}")
        lines.append(f"\n⚠️  {result.source_note}")
        return "\n".join(lines)

    except ValueError as exc:
        logger.error("Tool failed: %s | error=%s", tool_name, str(exc))
        return f"Customs lookup error: {exc}"
    except Exception as exc:
        logger.error("Tool failed: %s | error=%s", tool_name, str(exc))
        return f"Unexpected error in lookup_local_customs: {exc}"

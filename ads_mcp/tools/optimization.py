"""Read-only optimization score tools.

Always mounted (including in read-only mode) — they mutate nothing.
Writes (apply / dismiss) live in ``recommendations.py``.
"""

from typing import Any, Dict, List

from mcp.types import ToolAnnotations

import ads_mcp.utils as utils
from ads_mcp.coordinator import mcp

# Recommendations that raise spend. Never applied by this server: the
# account owner's standing rule is that budgets are never increased.
# Dismissing them is allowed (it also raises the optimization score).
BUDGET_INCREASE_TYPES = frozenset(
    {
        "CAMPAIGN_BUDGET",
        "FORECASTING_CAMPAIGN_BUDGET",
        "MARGINAL_ROI_CAMPAIGN_BUDGET",
        "MOVE_UNUSED_BUDGET",
        "RAISE_BUDGET_PERFORMANCE_TOO_LOW",
    }
)

# Recommendations that can change traffic, bidding or campaign structure in
# ways that often hurt results. Applying them needs confirm_risky=True;
# usually the right move is to dismiss them.
RISKY_TYPES = frozenset(
    {
        "KEYWORD",
        "KEYWORD_MATCH_TYPE",
        "USE_BROAD_MATCH_KEYWORD",
        "SEARCH_PARTNERS_OPT_IN",
        "DISPLAY_EXPANSION_OPT_IN",
        "TARGET_CPA_OPT_IN",
        "TARGET_ROAS_OPT_IN",
        "MAXIMIZE_CONVERSIONS_OPT_IN",
        "MAXIMIZE_CONVERSION_VALUE_OPT_IN",
        "MAXIMIZE_CLICKS_OPT_IN",
        "ENHANCED_CPC_OPT_IN",
        "RAISE_TARGET_CPA",
        "RAISE_TARGET_CPA_BID_TOO_LOW",
        "RAISE_TARGET_CPA_PERFORMANCE_BID_TOO_LOW",
        "LOWER_TARGET_ROAS",
        "LOWER_TARGET_ROAS_PERFORMANCE_BID_TOO_LOW",
        "SET_TARGET_CPA",
        "SET_TARGET_ROAS",
        "FORECASTING_SET_TARGET_CPA",
        "FORECASTING_SET_TARGET_ROAS",
        "PERFORMANCE_MAX_OPT_IN",
        "PERFORMANCE_MAX_FINAL_URL_OPT_IN",
        "UPGRADE_LOCAL_CAMPAIGN_TO_PERFORMANCE_MAX",
        "UPGRADE_SMART_SHOPPING_CAMPAIGN_TO_PERFORMANCE_MAX",
        "MIGRATE_DYNAMIC_SEARCH_ADS_CAMPAIGN_TO_PERFORMANCE_MAX",
        "CUSTOM_AUDIENCE_OPT_IN",
        "OPTIMIZE_FOR_NEW_CUSTOMERS",
    }
)


def classify(rec_type: str) -> str:
    """Suggested handling: 'dismiss_only', 'review' or 'apply'."""
    t = str(rec_type).split(".")[-1].upper()
    if t in BUDGET_INCREASE_TYPES:
        return "dismiss_only"
    if t in RISKY_TYPES:
        return "review"
    return "apply"


def list_open_recommendations(customer_id: str) -> List[Dict[str, Any]]:
    rows = utils.run_query(
        customer_id,
        "SELECT recommendation.resource_name, recommendation.type, "
        "recommendation.campaign, recommendation.ad_group, "
        "recommendation.impact.base_metrics.clicks, "
        "recommendation.impact.potential_metrics.clicks, "
        "recommendation.impact.base_metrics.conversions, "
        "recommendation.impact.potential_metrics.conversions, "
        "recommendation.impact.base_metrics.cost_micros, "
        "recommendation.impact.potential_metrics.cost_micros "
        "FROM recommendation WHERE recommendation.dismissed = FALSE",
    )
    for r in rows:
        r["suggested_handling"] = classify(r.get("recommendation.type", ""))
    return rows


def read_scores(customer_id: str) -> Dict[str, Any]:
    account = utils.run_query(
        customer_id,
        "SELECT customer.id, customer.descriptive_name, "
        "customer.optimization_score, customer.optimization_score_weight "
        "FROM customer",
    )
    campaigns = utils.run_query(
        customer_id,
        "SELECT campaign.id, campaign.name, campaign.status, "
        "campaign.optimization_score FROM campaign "
        "WHERE campaign.status = 'ENABLED'",
    )
    return {"account": account[0] if account else None, "campaigns": campaigns}


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
def get_optimization_score(customer_id: str) -> Dict[str, Any]:
    """Shows the account's optimization score (0–1, i.e. 0–100%), each
    enabled campaign's score, and every open recommendation with its
    estimated impact.

    Each recommendation has ``suggested_handling``:
    - ``dismiss_only``: raises budget/spend — never apply, only dismiss.
    - ``review``: can change traffic, bidding or structure — explain the
      trade-off to the user; usually dismiss.
    - ``apply``: low-risk (assets, ad strength, ad rotation, tag fixes).

    Both applying and dismissing a recommendation raise the score. Use
    `apply_recommendations` / `dismiss_recommendations` to act.

    Args:
        customer_id: The Google Ads account.
    """
    result = read_scores(customer_id)
    result["recommendations"] = list_open_recommendations(customer_id)
    return result

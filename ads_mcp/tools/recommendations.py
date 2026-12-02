"""Apply / dismiss Google Ads recommendations to raise optimization score.

The Recommendation API has no server-side validate_only, so
``validate_only=True`` here is a local preview: it lists what would be
applied/dismissed and refuses nothing silently, without calling the API.
After a real change the score and the open recommendations are read back.
"""

import json
from typing import Any, Dict, List

from fastmcp.exceptions import ToolError
from google.ads.googleads.errors import GoogleAdsException
from mcp.types import ToolAnnotations

import ads_mcp.utils as utils
from ads_mcp.coordinator import mcp
from ads_mcp.tools.optimization import (
    classify,
    list_open_recommendations,
    read_scores,
)


def _as_list(value: Any, name: str) -> List[str]:
    """Some MCP clients send arrays as JSON strings; accept both."""
    if value is None:
        return []
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except ValueError:
            parsed = [value]
        value = parsed if isinstance(parsed, list) else [parsed]
    if not isinstance(value, list):
        raise ToolError(f"'{name}' must be a list of strings.")
    return [str(v).strip() for v in value if str(v).strip()]


def _resolve(customer_id: str, resource_names: List[str]) -> List[Dict]:
    """Matches the requested resource names to open recommendations."""
    cid = utils.clean_customer_id(customer_id)
    open_recs = {
        r["recommendation.resource_name"]: r
        for r in list_open_recommendations(cid)
    }
    selected, missing = [], []
    for rn in resource_names:
        if rn in ("ALL", "*"):
            selected.extend(open_recs.values())
            continue
        if rn in open_recs:
            selected.append(open_recs[rn])
        else:
            missing.append(rn)
    if missing:
        raise ToolError(
            "Not open recommendations in this account (already applied/"
            f"dismissed or wrong id): {missing}. Call get_optimization_score "
            "for current resource names."
        )
    # de-duplicate, keep order
    seen, out = set(), []
    for r in selected:
        rn = r["recommendation.resource_name"]
        if rn not in seen:
            seen.add(rn)
            out.append(r)
    return out


def _call(service_method: str, request_type: str, op_type: str, cid, recs):
    utils.set_target_customer_id(cid)
    client = utils.get_googleads_client()
    service = client.get_service("RecommendationService")
    request = client.get_type(request_type)
    request.customer_id = cid
    request.partial_failure = True
    for r in recs:
        op = client.get_type(op_type)
        op.resource_name = r["recommendation.resource_name"]
        request.operations.append(op)
    try:
        response = getattr(service, service_method)(request=request)
    except GoogleAdsException as ex:
        raise utils.to_tool_error(ex)
    error = None
    if (
        response.partial_failure_error
        and response.partial_failure_error.message
    ):
        error = response.partial_failure_error.message
    return error


def _after(cid: str, recs: List[Dict], partial_error) -> Dict[str, Any]:
    still_open = {
        r["recommendation.resource_name"]
        for r in list_open_recommendations(cid)
    }
    done = [
        r["recommendation.resource_name"]
        for r in recs
        if r["recommendation.resource_name"] not in still_open
    ]
    failed = [
        r["recommendation.resource_name"]
        for r in recs
        if r["recommendation.resource_name"] in still_open
    ]
    result = {
        "validate_only": False,
        "done": done,
        "not_persisted": failed,
        "persisted": not failed,
        "scores_after": read_scores(cid),
    }
    if partial_error:
        result["errors"] = partial_error
    return result


@mcp.tool(annotations=ToolAnnotations(destructiveHint=True))
def apply_recommendations(
    customer_id: str,
    resource_names: List[str],
    confirm_risky: bool = False,
    validate_only: bool = False,
) -> Dict[str, Any]:
    """Applies Google Ads recommendations (raises the optimization score)
    using Google's suggested values.

    Safety:
    - Budget-increasing recommendations (suggested_handling
      ``dismiss_only``) are always refused — dismiss them instead.
    - ``review`` recommendations (match types, broad match, keywords,
      bid-strategy/target changes, network opt-ins, PMax upgrades) are
      refused unless confirm_risky=True, which must only be set after the
      user explicitly approved that specific recommendation.

    Get resource names from `get_optimization_score`.

    Args:
        customer_id: The Google Ads account.
        resource_names: Recommendation resource names
            (customers/123/recommendations/abc).
        confirm_risky: Allow ``review`` recommendations.
        validate_only: If True, only previews what would be applied
            (no API call — this API has no server-side validation).
    """
    cid = utils.clean_customer_id(customer_id)
    names = _as_list(resource_names, "resource_names")
    if not names:
        raise ToolError("Provide at least one recommendation resource name.")
    recs = _resolve(cid, names)

    blocked = [
        r for r in recs if classify(r["recommendation.type"]) == "dismiss_only"
    ]
    if blocked:
        raise ToolError(
            "Refused: these recommendations increase budget and are never "
            "applied (account rule). Dismiss them instead: "
            f"{[r['recommendation.resource_name'] for r in blocked]}"
        )
    risky = [r for r in recs if classify(r["recommendation.type"]) == "review"]
    if risky and not _bool(confirm_risky):
        raise ToolError(
            "These recommendations can change traffic, bidding or campaign "
            "structure and need explicit user approval (confirm_risky=true): "
            + ", ".join(
                f"{r['recommendation.resource_name']} "
                f"({r['recommendation.type']})"
                for r in risky
            )
        )

    if _bool(validate_only):
        return {
            "validate_only": True,
            "message": "Preview only. Nothing was applied.",
            "would_apply": recs,
        }
    err = _call(
        "apply_recommendation",
        "ApplyRecommendationRequest",
        "ApplyRecommendationOperation",
        cid,
        recs,
    )
    return _after(cid, recs, err)


@mcp.tool(annotations=ToolAnnotations(destructiveHint=True))
def dismiss_recommendations(
    customer_id: str,
    resource_names: List[str],
    validate_only: bool = False,
) -> Dict[str, Any]:
    """Dismisses Google Ads recommendations. Dismissing does not change any
    campaign, and it raises the optimization score just like applying —
    the safe way to clear budget increases and other unwanted suggestions.

    Pass ["ALL"] to dismiss every open recommendation in the account.

    Args:
        customer_id: The Google Ads account.
        resource_names: Recommendation resource names, or ["ALL"].
        validate_only: If True, only previews what would be dismissed
            (no API call — this API has no server-side validation).
    """
    cid = utils.clean_customer_id(customer_id)
    names = _as_list(resource_names, "resource_names")
    if not names:
        raise ToolError("Provide at least one recommendation resource name.")
    recs = _resolve(cid, names)
    if not recs:
        return {
            "validate_only": _bool(validate_only),
            "message": "Nothing open.",
        }
    if _bool(validate_only):
        return {
            "validate_only": True,
            "message": "Preview only. Nothing was dismissed.",
            "would_dismiss": recs,
        }
    err = _call(
        "dismiss_recommendation",
        "DismissRecommendationRequest",
        "DismissRecommendationRequest.DismissRecommendationOperation",
        cid,
        recs,
    )
    return _after(cid, recs, err)


def _bool(v: Any) -> bool:
    if isinstance(v, str):
        return v.strip().lower() in ("1", "true", "yes")
    return bool(v)

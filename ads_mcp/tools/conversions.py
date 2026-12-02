"""Tools for managing conversion actions (what Smart Bidding optimizes to).

Every write here uses an explicit update_mask. An auto-generated mask
(protobuf_helpers.field_mask) compares values against proto defaults, so
setting a boolean to False produced an empty mask: the API accepted the
request and changed nothing. After each real change the resource is read
back and the actual state is returned, with ``persisted`` telling whether
the API kept it.
"""

import json
from typing import Any, Dict, List

from fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations

import ads_mcp.utils as utils
from ads_mcp.coordinator import mcp


def _as_goal_list(goals: Any) -> List[Dict[str, Any]]:
    """Some MCP clients send arrays as JSON strings; accept both."""
    if isinstance(goals, str):
        try:
            goals = json.loads(goals)
        except ValueError:
            raise ToolError("'goals' must be a list of objects.")
    if isinstance(goals, dict):
        goals = [goals]
    if not isinstance(goals, list) or not goals:
        raise ToolError("'goals' must be a non-empty list of objects.")
    return goals


def _as_bool(value: Any, name: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.strip().lower() in ("true", "false"):
        return value.strip().lower() == "true"
    raise ToolError(f"'{name}' must be true or false.")


def _parse_goals(client, goals: Any) -> List[tuple]:
    """Returns (CATEGORY, ORIGIN, biddable) tuples, validating enum names."""
    parsed = []
    for g in _as_goal_list(goals):
        if not isinstance(g, dict):
            raise ToolError(f"Each goal must be an object, got: {g}")
        cat = str(g.get("category", "")).strip().upper()
        org = str(g.get("origin", "")).strip().upper()
        try:
            client.enums.ConversionActionCategoryEnum[cat]
            client.enums.ConversionOriginEnum[org]
        except KeyError as e:
            raise ToolError(f"Unknown category/origin in {g}: {e}")
        if "biddable" not in g:
            raise ToolError(f"Missing 'biddable' in {g}")
        parsed.append((cat, org, _as_bool(g["biddable"], "biddable")))
    return parsed


def _read_conversion_action(cid: str, conversion_action_id: str) -> Dict:
    rows = utils.run_query(
        cid,
        "SELECT conversion_action.id, conversion_action.name, "
        "conversion_action.primary_for_goal, conversion_action.status, "
        "conversion_action.category, conversion_action.origin, "
        "conversion_action.type "
        "FROM conversion_action "
        f"WHERE conversion_action.id = {int(conversion_action_id)}",
    )
    if not rows:
        raise ToolError(
            f"Conversion action {conversion_action_id} not found in account "
            f"{cid}. Use list_conversion_actions to get valid ids."
        )
    return rows[0]


def _read_customer_goal(cid: str, category: str, origin: str) -> Dict | None:
    rows = utils.run_query(
        cid,
        "SELECT customer_conversion_goal.category, "
        "customer_conversion_goal.origin, customer_conversion_goal.biddable "
        "FROM customer_conversion_goal "
        f"WHERE customer_conversion_goal.category = '{category}' "
        f"AND customer_conversion_goal.origin = '{origin}'",
    )
    return rows[0] if rows else None


def _enum_name(value: Any) -> str:
    return str(value).split(".")[-1].upper()


@mcp.tool(annotations=ToolAnnotations(destructiveHint=True))
def set_conversion_action_primary(
    customer_id: str,
    conversion_action_id: str,
    primary: bool,
    validate_only: bool = False,
) -> Dict[str, Any]:
    """Marks a conversion action as primary (optimized toward by Smart
    Bidding) or secondary (observed/reported only) — the "Principal" /
    "Secundária" switch in the Google Ads UI.

    After the change the conversion action is read back: ``persisted``
    says whether the API really kept the new value, and ``current`` shows
    the real state. ``account_goal`` shows whether the goal (category +
    origin) this action belongs to is an account-default goal; a primary
    action whose goal is not an account default is not used by bidding
    in campaigns that follow account defaults — fix that with
    `set_customer_conversion_goals`.

    Note: some system-generated conversion actions (e.g. Local actions,
    store visits, Google-hosted) cannot be edited via the API; the error
    will say so. For those, use `set_campaign_conversion_goals`.

    Args:
        customer_id: The Google Ads account.
        conversion_action_id: The numeric id of the conversion action
            (from `list_conversion_actions`).
        primary: True = primary (Principal), False = secondary
            (Secundária).
        validate_only: If True, only validates the request.
    """
    primary = _as_bool(primary, "primary")
    client = utils.get_googleads_client()
    cid = utils.clean_customer_id(customer_id)
    service = client.get_service("ConversionActionService")
    op = client.get_type("ConversionActionOperation")
    action = op.update
    action.resource_name = service.conversion_action_path(
        cid, str(conversion_action_id).strip()
    )
    action.primary_for_goal = primary
    # Explicit mask: False is the proto default and an auto mask drops it.
    op.update_mask.paths.append("primary_for_goal")

    result = utils.mutate(
        "ConversionActionService",
        "MutateConversionActionsRequest",
        "mutate_conversion_actions",
        customer_id,
        [op],
        validate_only,
    )
    if validate_only:
        return result

    current = _read_conversion_action(cid, conversion_action_id)
    persisted = bool(current.get("conversion_action.primary_for_goal")) == (
        primary
    )
    result["persisted"] = persisted
    result["current"] = current

    category = _enum_name(current.get("conversion_action.category", ""))
    origin = _enum_name(current.get("conversion_action.origin", ""))
    goal = None
    try:
        goal = _read_customer_goal(cid, category, origin)
    except ToolError:
        pass
    result["account_goal"] = goal
    if not persisted:
        result["warning"] = (
            "The API accepted the request but the conversion action still "
            "shows primary_for_goal="
            f"{current.get('conversion_action.primary_for_goal')}. This "
            "action is probably managed by Google (system-generated). Use "
            "set_campaign_conversion_goals to control what each campaign "
            "optimizes toward, or change it manually in Google Ads."
        )
    elif primary and goal and not goal.get("customer_conversion_goal.biddable"):
        result["warning"] = (
            f"The action is now primary, but its goal {category}/{origin} "
            "is not an account-default goal, so campaigns that use account "
            "defaults still won't bid on it. Call "
            "set_customer_conversion_goals with "
            f'[{{"category": "{category}", "origin": "{origin}", '
            '"biddable": true}] to fix that.'
        )
    return result


@mcp.tool(annotations=ToolAnnotations(destructiveHint=True))
def set_customer_conversion_goals(
    customer_id: str,
    goals: List[Dict[str, Any]],
    validate_only: bool = False,
) -> Dict[str, Any]:
    """Sets which conversion goals (category + origin) are account-default
    goals — the "Use as account-default goal" option in Google Ads
    (Metas > Resumo). Campaigns that use account-default goals optimize
    toward the primary actions of every biddable goal.

    After the change the goals are read back; ``persisted`` says whether
    every value stuck and ``current`` shows the real state.

    Args:
        customer_id: The Google Ads account.
        goals: Entries like {"category": "PHONE_CALL_LEAD",
            "origin": "WEBSITE", "biddable": true}. Use
            ConversionActionCategoryEnum / ConversionOriginEnum names
            (e.g. PHONE_CALL_LEAD, SUBMIT_LEAD_FORM, CONTACT, PAGE_VIEW /
            WEBSITE, GOOGLE_HOSTED, CALL_FROM_ADS, APP).
        validate_only: If True, only validates the request.
    """
    client = utils.get_googleads_client()
    cid = utils.clean_customer_id(customer_id)
    parsed = _parse_goals(client, goals)

    operations = []
    for cat, org, biddable in parsed:
        op = client.get_type("CustomerConversionGoalOperation")
        goal = op.update
        goal.resource_name = (
            f"customers/{cid}/customerConversionGoals/{cat}~{org}"
        )
        goal.biddable = biddable
        op.update_mask.paths.append("biddable")
        operations.append(op)

    result = utils.mutate(
        "CustomerConversionGoalService",
        "MutateCustomerConversionGoalsRequest",
        "mutate_customer_conversion_goals",
        customer_id,
        operations,
        validate_only,
    )
    if validate_only:
        return result

    current = []
    persisted = True
    for cat, org, biddable in parsed:
        row = _read_customer_goal(cid, cat, org)
        current.append(row)
        if not row or bool(row.get("customer_conversion_goal.biddable")) != (
            biddable
        ):
            persisted = False
    result["persisted"] = persisted
    result["current"] = current
    return result


@mcp.tool(annotations=ToolAnnotations(destructiveHint=True))
def set_campaign_conversion_goals(
    customer_id: str,
    campaign_id: str,
    goals: List[Dict[str, Any]],
    validate_only: bool = False,
) -> Dict[str, Any]:
    """Overrides, per campaign, which conversion goals Smart Bidding
    optimizes toward — regardless of the account-level primary/secondary
    settings.

    Use this when account-level conversion actions can't be edited (e.g.
    system-generated "Local actions") but a campaign must optimize only
    to real outcomes such as phone calls. This switches the campaign to
    campaign-level goal configuration and sets each listed goal's
    biddable flag; include every category/origin combination that exists
    in the account, marking the ones to optimize toward biddable=true
    and the rest biddable=false.

    After the change the campaign's goals are read back; ``persisted``
    says whether every value stuck and ``current`` shows the real state.

    Args:
        customer_id: The Google Ads account.
        campaign_id: The campaign to configure.
        goals: Entries like {"category": "PHONE_CALL_LEAD",
            "origin": "WEBSITE", "biddable": true}. Categories/origins
            are ConversionActionCategoryEnum / ConversionOriginEnum
            names (e.g. PHONE_CALL_LEAD, PAGE_VIEW, CONTACT, ENGAGEMENT,
            GET_DIRECTIONS / WEBSITE, GOOGLE_HOSTED, CALL_FROM_ADS).
        validate_only: If True, only validates the requests.
    """
    client = utils.get_googleads_client()
    cid = utils.clean_customer_id(customer_id)
    campaign_id = str(int(str(campaign_id).strip()))
    parsed = _parse_goals(client, goals)

    # 1. Switch the campaign to campaign-level goal configuration.
    cfg_op = client.get_type("ConversionGoalCampaignConfigOperation")
    cfg = cfg_op.update
    cfg.resource_name = (
        f"customers/{cid}/conversionGoalCampaignConfigs/{campaign_id}"
    )
    cfg.goal_config_level = client.enums.GoalConfigLevelEnum.CAMPAIGN
    cfg_op.update_mask.paths.append("goal_config_level")
    utils.mutate(
        "ConversionGoalCampaignConfigService",
        "MutateConversionGoalCampaignConfigsRequest",
        "mutate_conversion_goal_campaign_configs",
        customer_id,
        [cfg_op],
        validate_only,
    )

    # 2. Set biddability per goal. Explicit mask: biddable=False is the
    # proto default and an auto mask would silently drop it.
    operations = []
    for cat, org, biddable in parsed:
        op = client.get_type("CampaignConversionGoalOperation")
        goal = op.update
        goal.resource_name = (
            f"customers/{cid}/campaignConversionGoals/"
            f"{campaign_id}~{cat}~{org}"
        )
        goal.biddable = biddable
        op.update_mask.paths.append("biddable")
        operations.append(op)
    result = utils.mutate(
        "CampaignConversionGoalService",
        "MutateCampaignConversionGoalsRequest",
        "mutate_campaign_conversion_goals",
        customer_id,
        operations,
        validate_only,
    )
    if validate_only:
        return result

    rows = utils.run_query(
        cid,
        "SELECT campaign_conversion_goal.category, "
        "campaign_conversion_goal.origin, campaign_conversion_goal.biddable "
        "FROM campaign_conversion_goal "
        f"WHERE campaign.id = {campaign_id}",
    )
    actual = {
        (
            _enum_name(r.get("campaign_conversion_goal.category")),
            _enum_name(r.get("campaign_conversion_goal.origin")),
        ): bool(r.get("campaign_conversion_goal.biddable"))
        for r in rows
    }
    result["persisted"] = all(
        actual.get((cat, org)) == biddable for cat, org, biddable in parsed
    )
    result["current"] = rows
    return result

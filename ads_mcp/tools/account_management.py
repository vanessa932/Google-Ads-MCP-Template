"""Tools that create Google Ads accounts under a manager (MCC) account."""

from typing import Any, Dict, Optional

from google.ads.googleads.errors import GoogleAdsException
from mcp.types import ToolAnnotations

import ads_mcp.utils as utils
from ads_mcp.coordinator import mcp


@mcp.tool(annotations=ToolAnnotations(destructiveHint=False))
def create_client_account(
    manager_customer_id: str,
    descriptive_name: str,
    currency_code: str = "BRL",
    time_zone: str = "America/Sao_Paulo",
    tracking_url_template: Optional[str] = None,
    final_url_suffix: Optional[str] = None,
    validate_only: bool = False,
) -> Dict[str, Any]:
    """Creates a new Google Ads client account under a manager (MCC).

    The new account starts with no campaigns and no billing, so it cannot
    spend anything until billing is set up in the Google Ads UI. Currency
    and time zone can NOT be changed after creation, so confirm them with
    the user before calling without validate_only.

    Args:
        manager_customer_id: The manager (MCC) account that will own the new
            account, digits only or in 123-456-7890 form.
        descriptive_name: Name of the new account (e.g. the client's name).
        currency_code: ISO 4217 currency code (default BRL). Permanent.
        time_zone: IANA time zone id (default America/Sao_Paulo). Permanent.
        tracking_url_template: Optional account-level tracking template.
        final_url_suffix: Optional account-level final URL suffix.
        validate_only: If True, only validates the request without creating
            anything.
    """
    manager_id = utils.clean_customer_id(manager_customer_id)
    utils.set_target_customer_id(manager_id)
    client = utils.get_googleads_client()
    service = client.get_service("CustomerService")

    customer = client.get_type("Customer")
    customer.descriptive_name = descriptive_name
    customer.currency_code = currency_code.strip().upper()
    customer.time_zone = time_zone.strip()
    if tracking_url_template:
        customer.tracking_url_template = tracking_url_template
    if final_url_suffix:
        customer.final_url_suffix = final_url_suffix

    try:
        response = service.create_customer_client(
            customer_id=manager_id,
            customer_client=customer,
            validate_only=validate_only,
        )
    except GoogleAdsException as ex:
        raise utils.to_tool_error(ex)

    if validate_only:
        return {
            "validate_only": True,
            "message": "Request is valid. No account was created.",
        }

    new_id = response.resource_name.removeprefix("customers/")
    result: Dict[str, Any] = {
        "validate_only": False,
        "resource_name": response.resource_name,
        "customer_id": new_id,
    }
    if getattr(response, "invitation_link", ""):
        result["invitation_link"] = response.invitation_link

    # A mutate response is not proof: read the new account back from the
    # manager's tree. A freshly created account can take a moment to show.
    try:
        rows = utils.run_query(
            manager_id,
            "SELECT customer_client.id, customer_client.descriptive_name, "
            "customer_client.status, customer_client.currency_code, "
            "customer_client.time_zone, customer_client.manager "
            "FROM customer_client "
            f"WHERE customer_client.id = {int(new_id)}",
        )
        result["verified"] = rows[0] if rows else None
        if not rows:
            result["note"] = (
                "Account created but not yet visible under the manager; "
                "check again in a few minutes."
            )
    except Exception as ex:  # verification is best-effort
        result["verified"] = None
        result["note"] = f"Created, but read-back failed: {ex}"
    return result

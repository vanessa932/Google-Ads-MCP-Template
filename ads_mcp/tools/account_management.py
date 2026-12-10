"""Tools that create Google Ads accounts under a manager (MCC) account."""

from typing import Any, Dict, Optional

from google.ads.googleads.errors import GoogleAdsException
from mcp.types import ToolAnnotations

import ads_mcp.utils as utils
from ads_mcp.coordinator import mcp

_ACCESS_ROLES = ("ADMIN", "STANDARD", "READ_ONLY", "EMAIL_ONLY")


@mcp.tool(annotations=ToolAnnotations(destructiveHint=False))
def create_client_account(
    manager_customer_id: str,
    descriptive_name: str,
    currency_code: str = "BRL",
    time_zone: str = "America/Sao_Paulo",
    tracking_url_template: Optional[str] = None,
    final_url_suffix: Optional[str] = None,
    admin_email: Optional[str] = None,
    admin_access_role: str = "ADMIN",
    validate_only: bool = False,
) -> Dict[str, Any]:
    """Creates a new Google Ads client account under a manager (MCC).

    Optionally invites a person by email at the same time (they receive an
    invitation and must accept it).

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
        admin_email: Optional email to invite to the new account.
        admin_access_role: Role for admin_email: ADMIN, STANDARD,
            READ_ONLY or EMAIL_ONLY (default ADMIN).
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

    request = client.get_type("CreateCustomerClientRequest")
    request.customer_id = manager_id
    client.copy_from(request.customer_client, customer)
    if admin_email:
        role = admin_access_role.strip().upper()
        if role not in _ACCESS_ROLES:
            raise ValueError(f"admin_access_role must be one of {_ACCESS_ROLES}")
        request.email_address = admin_email.strip()
        request.access_role = getattr(client.enums.AccessRoleEnum, role)
    request.validate_only = validate_only
    try:
        response = service.create_customer_client(request=request)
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
    if admin_email:
        result["invited"] = f"{admin_email} ({admin_access_role.upper()})"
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



@mcp.tool(annotations=ToolAnnotations(destructiveHint=False))
def invite_user_to_account(
    customer_id: str,
    email_address: str,
    access_role: str = "ADMIN",
    validate_only: bool = False,
) -> Dict[str, Any]:
    """Sends an email invitation giving a user access to a Google Ads
    account. The user must accept it from their inbox.

    Args:
        customer_id: The Google Ads account to grant access to.
        email_address: Email of the person to invite.
        access_role: ADMIN, STANDARD, READ_ONLY or EMAIL_ONLY
            (default ADMIN).
        validate_only: If True, only validates the request without
            sending anything.
    """
    role = access_role.strip().upper()
    if role not in _ACCESS_ROLES:
        raise ValueError(f"access_role must be one of {_ACCESS_ROLES}")
    cid = utils.clean_customer_id(customer_id)
    utils.set_target_customer_id(cid)
    client = utils.get_googleads_client()
    service = client.get_service("CustomerUserAccessInvitationService")
    op = client.get_type("CustomerUserAccessInvitationOperation")
    op.create.email_address = email_address.strip()
    op.create.access_role = getattr(client.enums.AccessRoleEnum, role)
    if validate_only:
        # This service has no validate_only flag: check inputs locally only.
        return {
            "validate_only": True,
            "message": (
                f"Would invite {email_address} as {role} to {cid}. "
                "Nothing was sent."
            ),
        }
    try:
        response = service.mutate_customer_user_access_invitation(
            customer_id=cid, operation=op
        )
    except GoogleAdsException as ex:
        raise utils.to_tool_error(ex)

    result: Dict[str, Any] = {
        "validate_only": False,
        "resource_name": response.result.resource_name,
    }
    try:
        rows = utils.run_query(
            cid,
            "SELECT customer_user_access_invitation.email_address, "
            "customer_user_access_invitation.access_role, "
            "customer_user_access_invitation.invitation_status "
            "FROM customer_user_access_invitation",
        )
        result["pending_invitations"] = rows
    except Exception as ex:  # best-effort read-back
        result["note"] = f"Invitation sent, but read-back failed: {ex}"
    return result

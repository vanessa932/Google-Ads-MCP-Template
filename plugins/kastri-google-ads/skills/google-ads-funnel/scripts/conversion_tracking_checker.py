#!/usr/bin/env python3
"""
conversion_tracking_checker.py — Audit a Google Ads conversion-tracking setup.

Bad tracking is worse than no tracking: it teaches Smart Bidding to chase the
wrong actions. This tool ingests a tracking-config JSON describing your
conversion actions and account settings, then reports the gaps that quietly
corrupt bidding and reporting, ranked by severity, each with a concrete fix.

It flags the high-leverage failures specifically:
  - a page view / pageview used as a PRIMARY conversion action
  - Enhanced Conversions for Leads/Web turned off
  - missing GA4 import or duplicate counting (GA4 import AND a Google Ads tag)
  - auto-tagging (gclid) disabled, which breaks Enhanced Conversions and import
  - Consent Mode v2 absent in EEA/UK markets
  - last-click attribution where data-driven is available
  - conversion windows that are too short for the sales cycle
  - "every" count used on lead-gen actions (inflates volume)

Usage:
  python3 conversion_tracking_checker.py --config config.json
  python3 conversion_tracking_checker.py --demo
  python3 conversion_tracking_checker.py --demo --json

config.json shape:
{
  "account": {
    "auto_tagging": true,
    "ga4_import": true,
    "google_ads_tag": false,
    "enhanced_conversions": true,
    "consent_mode": "advanced",      // "none" | "basic" | "advanced"
    "attribution_model": "data_driven", // "last_click" | "data_driven"
    "markets": ["US", "DE"]
  },
  "conversion_actions": [
    {"name": "Purchase", "category": "purchase", "primary": true,
     "count": "one", "window_days": 30, "value_tracked": true}
  ]
}
"""

import argparse
import json
import sys

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}

# Conversion categories that are NOT real outcomes and must never be primary.
PAGEVIEW_CATEGORIES = {"page_view", "pageview", "page view", "other"}
EEA_UK_MARKETS = {
    "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR",
    "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK",
    "SI", "ES", "SE", "IS", "LI", "NO", "GB", "UK",
}


def _finding(severity, area, issue, fix):
    return {"severity": severity, "area": area, "issue": issue, "fix": fix}


def check_account(acct):
    """Audit account-level tracking settings."""
    findings = []

    if not acct.get("auto_tagging", False):
        findings.append(_finding(
            "critical", "auto-tagging / gclid",
            "Auto-tagging is OFF, so gclid is not captured.",
            "Turn on auto-tagging in Account Settings. Without gclid you cannot "
            "import GA4 conversions accurately or run Enhanced Conversions."))

    ga4 = acct.get("ga4_import", False)
    tag = acct.get("google_ads_tag", False)
    if ga4 and tag:
        findings.append(_finding(
            "high", "duplicate counting",
            "Both GA4 import AND a Google Ads conversion tag are active for the "
            "same actions — conversions are likely double-counted.",
            "Pick one source of truth. Prefer GA4 import for a unified model, "
            "or use the Google Ads tag, but not both for the same event."))
    if not ga4 and not tag:
        findings.append(_finding(
            "critical", "no conversion source",
            "No conversion source configured (no GA4 import, no Google Ads tag).",
            "Install the Google Ads tag via GTM or import GA4 key events. With "
            "no source, Smart Bidding is flying blind."))

    if not acct.get("enhanced_conversions", False):
        findings.append(_finding(
            "high", "Enhanced Conversions",
            "Enhanced Conversions is OFF — you lose ~5-15% of attributable "
            "conversions to browser restrictions and ITP.",
            "Enable Enhanced Conversions for Leads (CRM hashing) or for Web "
            "(first-party hashed email/phone) to recover lost matches."))

    cm = (acct.get("consent_mode") or "none").lower()
    markets = {m.upper() for m in acct.get("markets", [])}
    in_eea = bool(markets & EEA_UK_MARKETS)
    if in_eea and cm in ("none", "basic"):
        findings.append(_finding(
            "critical" if cm == "none" else "high", "Consent Mode v2",
            f"Targeting EEA/UK markets with consent mode '{cm}'. Without "
            "Advanced Consent Mode v2, declined visitors produce zero data and "
            "Google may stop accepting ad signals in the EEA.",
            "Implement Consent Mode v2 (advanced) via your CMP + GTM so declined "
            "users are modeled rather than dropped."))

    attr = (acct.get("attribution_model") or "").lower()
    if attr == "last_click":
        findings.append(_finding(
            "medium", "attribution model",
            "Using last-click attribution. It chronically undervalues upper-funnel "
            "keywords and misguides budget.",
            "Switch to data-driven attribution once the action has enough volume "
            "(Google enables it automatically with sufficient data)."))

    return findings


def check_actions(actions):
    """Audit each conversion action."""
    findings = []
    primaries = [a for a in actions if a.get("primary")]

    if not primaries:
        findings.append(_finding(
            "critical", "primary actions",
            "No PRIMARY conversion action defined — Smart Bidding has nothing to "
            "optimize toward.",
            "Mark your true business outcome (purchase, qualified lead) as primary; "
            "everything else as secondary (observation only)."))

    for a in actions:
        name = a.get("name", "unnamed")
        category = (a.get("category") or "").lower().strip()
        is_primary = a.get("primary", False)
        count = (a.get("count") or "").lower()
        window = a.get("window_days")
        value_tracked = a.get("value_tracked", None)

        # Pageview as primary — the cardinal sin.
        if is_primary and category in PAGEVIEW_CATEGORIES:
            findings.append(_finding(
                "critical", f"action: {name}",
                f"'{name}' is a page view / non-outcome category but is set as a "
                "PRIMARY conversion. This inflates conversion counts and trains "
                "bidding to buy traffic, not customers.",
                "Demote it to secondary (or delete it) and make a real outcome "
                "the primary action."))

        # 'every' count on lead-gen inflates volume.
        if count == "every" and category in ("lead", "submit_lead_form", "signup", "contact"):
            findings.append(_finding(
                "medium", f"action: {name}",
                f"'{name}' counts EVERY conversion on a lead action — repeat form "
                "submits inflate lead volume.",
                "Set count to 'One' for lead-gen actions; reserve 'Every' for "
                "purchases where each transaction is a distinct sale."))

        # Conversion window too short.
        if isinstance(window, (int, float)) and window < 30 and is_primary:
            findings.append(_finding(
                "medium", f"action: {name}",
                f"'{name}' has a {int(window)}-day conversion window. Short windows "
                "drop delayed conversions and starve the bidding model.",
                "Use 30 days for lead gen and up to 90 days for high-consideration "
                "purchases to capture the full sales cycle."))

        # Value tracking missing on purchase/value-based action.
        if value_tracked is False and category in ("purchase", "sale"):
            findings.append(_finding(
                "high", f"action: {name}",
                f"'{name}' is a purchase action with no conversion value — you "
                "cannot run tROAS or value-based bidding.",
                "Pass dynamic transaction value (and currency) so the model can "
                "optimize for revenue, not just count."))

    findings.sort(key=lambda f: SEVERITY_ORDER.get(f["severity"], 99))
    return findings


def audit(config):
    acct_findings = check_account(config.get("account", {}))
    action_findings = check_actions(config.get("conversion_actions", []))
    all_findings = acct_findings + action_findings
    all_findings.sort(key=lambda f: SEVERITY_ORDER.get(f["severity"], 99))

    counts = {sev: 0 for sev in SEVERITY_ORDER}
    for f in all_findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1

    # A trust score: start at 100, subtract weighted penalties.
    penalty = counts["critical"] * 25 + counts["high"] * 12 + counts["medium"] * 5 + counts["low"] * 2
    trust_score = max(0, 100 - penalty)

    return {
        "trust_score": trust_score,
        "severity_counts": counts,
        "blocking": counts["critical"] > 0,
        "findings": all_findings,
    }


DEMO_CONFIG = {
    "account": {
        "auto_tagging": True,
        "ga4_import": True,
        "google_ads_tag": True,
        "enhanced_conversions": False,
        "consent_mode": "basic",
        "attribution_model": "last_click",
        "markets": ["DE", "FR", "GB"],
    },
    "conversion_actions": [
        {"name": "Purchase", "category": "purchase", "primary": True,
         "count": "one", "window_days": 30, "value_tracked": True},
        {"name": "Pricing Page View", "category": "page_view", "primary": True,
         "count": "every", "window_days": 30, "value_tracked": False},
        {"name": "Newsletter Signup", "category": "signup", "primary": False,
         "count": "every", "window_days": 7, "value_tracked": False},
    ],
}


def print_report(result):
    print("=" * 64)
    print("  GOOGLE ADS CONVERSION TRACKING AUDIT")
    print("=" * 64)
    c = result["severity_counts"]
    print(f"  Tracking trust score: {result['trust_score']}/100")
    print(f"  Findings: {c['critical']} critical, {c['high']} high, "
          f"{c['medium']} medium, {c['low']} low")
    if result["blocking"]:
        print("  STATUS: BLOCKING — fix critical items before trusting any report.")
    print("=" * 64)
    if not result["findings"]:
        print("  No gaps detected. Tracking setup looks clean.")
        return
    for f in result["findings"]:
        print(f"\n  [{f['severity'].upper()}] {f['area']}")
        print(f"    Issue: {f['issue']}")
        print(f"    Fix:   {f['fix']}")


def main():
    p = argparse.ArgumentParser(
        description="Audit a Google Ads conversion-tracking configuration for gaps.")
    p.add_argument("--config", help="Path to tracking-config JSON")
    p.add_argument("--demo", action="store_true", help="Run on a built-in sample config")
    p.add_argument("--json", action="store_true", help="Output as JSON")
    args = p.parse_args()

    if args.config:
        with open(args.config) as f:
            config = json.load(f)
    else:
        if not args.json and not args.demo:
            print("No --config given — running on the built-in demo config.\n")
        config = DEMO_CONFIG

    result = audit(config)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print_report(result)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Google Ads RSA and Performance Max Asset Validator
--------------------------------------------------
Validates Google Ads ad copy against character limits and editorial policy.
Checks Responsive Search Ads (up to 15 headlines x 30 chars, up to 4
descriptions x 90 chars, 2 display paths x 15 chars) and Performance Max asset
groups (5 headlines x 30, 5 long headlines x 90, 5 descriptions x 90, 1 short
description x 60). Flags policy red flags (trademark, prohibited/superlative
phrases, ALL CAPS, excessive punctuation, suspicious claims) and scores 0-100.

Usage:
    python3 rsa_validator.py --demo                 # runs embedded sample assets
    python3 rsa_validator.py --file ads.json        # validates a JSON file
    python3 rsa_validator.py --demo --json          # machine-readable output
    echo '{"type":"rsa","headlines":["My headline"]}' | python3 rsa_validator.py

JSON input (one object or a list):
    RSA:
      {"type": "rsa",
       "headlines": ["...", ...],        # up to 15, max 30 chars
       "descriptions": ["...", ...],     # up to 4, max 90 chars
       "path1": "...", "path2": "...",   # optional, max 15 chars each
       "final_url": "..."}
    Performance Max asset group:
      {"type": "pmax",
       "headlines": ["...", ...],            # up to 5, max 30
       "long_headlines": ["...", ...],       # up to 5, max 90
       "descriptions": ["...", ...],         # up to 5, max 90
       "short_description": "..."}           # 1, max 60
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from typing import Dict, List, Tuple


# ---------------------------------------------------------------------------
# Google Ads specifications
# ---------------------------------------------------------------------------
SPECS = {
    "rsa": {
        "name": "Responsive Search Ad",
        "headline_max": 30, "headline_count_max": 15, "headline_count_min": 3,
        "description_max": 90, "description_count_max": 4, "description_count_min": 2,
        "path_max": 15, "path_count_max": 2,
    },
    "pmax": {
        "name": "Performance Max asset group",
        "headline_max": 30, "headline_count_max": 5, "headline_count_min": 3,
        "long_headline_max": 90, "long_headline_count_max": 5, "long_headline_count_min": 1,
        "description_max": 90, "description_count_max": 5, "description_count_min": 2,
        "short_description_max": 60,
    },
}

# Competitor / platform names that commonly trigger trademark policy review.
TRADEMARKED_TERMS = [
    "google", "facebook", "instagram", "youtube", "tiktok", "twitter", "linkedin",
    "amazon", "apple", "microsoft", "salesforce", "hubspot", "shopify", "slack",
]

# Superlatives and clickbait that Google's editorial policy restricts unless
# substantiated. "Free" is allowed when genuine; it is flagged for review.
PROHIBITED_PHRASES = [
    "click here", "guaranteed", "100% free", "act now", "best in class",
    "world's best", "#1", "number one", "no risk", "you won't believe",
    "limited time offer",
]

# Patterns Google routinely disapproves: financial/health outcome claims.
SUSPICIOUS_PATTERNS = [
    r"\$\d{2,}[k+]?\s*(per|/|a)\s*(day|week|month)",
    r"\d{2,}%\s*(return|roi|profit|gain|off)\b",
    r"(cure|treat|heal|eliminate)\s+\w+",
    r"lose\s+\d+\s*(pound|lb|kg)",
]


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

def count_chars(text: str) -> int:
    return len(text.strip())


def check_all_caps(text: str) -> List[str]:
    """Flag words over 3 letters that are fully uppercase (acronyms excepted)."""
    out = []
    for word in text.split():
        alpha = re.sub(r"[^a-zA-Z]", "", word)
        if len(alpha) > 3 and alpha.isupper():
            out.append(word)
    return out


def check_excessive_punctuation(text: str) -> List[str]:
    return re.findall(r"[!?\.]{2,}", text)


def check_trademark_mentions(text: str) -> List[str]:
    low = text.lower()
    return [t for t in TRADEMARKED_TERMS if re.search(r"\b" + re.escape(t) + r"\b", low)]


def check_prohibited_phrases(text: str) -> List[str]:
    low = text.lower()
    return [p for p in PROHIBITED_PHRASES if p in low]


def check_suspicious_claims(text: str) -> List[str]:
    return [p for p in SUSPICIOUS_PATTERNS if re.search(p, text, re.IGNORECASE)]


def run_policy_checks(text: str, issues: Dict[str, list]) -> None:
    for word in check_all_caps(text):
        issues["all_caps"].append(word)
    for p in check_excessive_punctuation(text):
        issues["excessive_punctuation"].append(p)
    for t in check_trademark_mentions(text):
        issues["trademark_mention"].append(t)
    for p in check_prohibited_phrases(text):
        issues["prohibited_phrase"].append(p)
    for s in check_suspicious_claims(text):
        issues["suspicious_claim"].append(s)


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def score(issues: Dict[str, list]) -> int:
    s = 100
    deductions = {
        "char_over_limit": 20, "all_caps": 15, "excessive_punctuation": 10,
        "trademark_mention": 25, "prohibited_phrase": 15, "suspicious_claim": 30,
        "count_too_few": 12, "count_too_many": 5,
    }
    for cat, items in issues.items():
        if items:
            s -= deductions.get(cat, 5) * min(len(items), 3)
    return max(0, s)


# ---------------------------------------------------------------------------
# Validators
# ---------------------------------------------------------------------------

def _validate_text_list(label: str, items: List[str], max_chars: int,
                        report: List[str], issues: Dict[str, list],
                        policy: bool = True) -> None:
    for i, txt in enumerate(items, start=1):
        n = count_chars(txt)
        ok = "OK" if n <= max_chars else "OVER"
        if n > max_chars:
            issues["char_over_limit"].append(f"{label} {i}: {n} chars (max {max_chars})")
        report.append(f"  {label} {i}: [{ok}] '{txt}' ({n}/{max_chars})")
        if policy:
            run_policy_checks(txt, issues)


def validate_rsa(ad: Dict) -> Tuple[List[str], Dict[str, list]]:
    spec = SPECS["rsa"]
    issues: Dict[str, list] = defaultdict(list)
    report: List[str] = []
    headlines = ad.get("headlines", [])
    descriptions = ad.get("descriptions", [])

    if len(headlines) < spec["headline_count_min"]:
        issues["count_too_few"].append(f"Need >= {spec['headline_count_min']} headlines, got {len(headlines)}")
    if len(headlines) > spec["headline_count_max"]:
        issues["count_too_many"].append(f"Max {spec['headline_count_max']} headlines, got {len(headlines)}")
    if len(descriptions) < spec["description_count_min"]:
        issues["count_too_few"].append(f"Need >= {spec['description_count_min']} descriptions, got {len(descriptions)}")
    if len(descriptions) > spec["description_count_max"]:
        issues["count_too_many"].append(f"Max {spec['description_count_max']} descriptions, got {len(descriptions)}")

    _validate_text_list("Headline", headlines, spec["headline_max"], report, issues)
    _validate_text_list("Description", descriptions, spec["description_max"], report, issues)

    for key in ("path1", "path2"):
        p = ad.get(key)
        if p:
            n = count_chars(p)
            ok = "OK" if n <= spec["path_max"] else "OVER"
            if n > spec["path_max"]:
                issues["char_over_limit"].append(f"{key}: {n} chars (max {spec['path_max']})")
            report.append(f"  {key}: [{ok}] '{p}' ({n}/{spec['path_max']})")

    return report, dict(issues)


def validate_pmax(ad: Dict) -> Tuple[List[str], Dict[str, list]]:
    spec = SPECS["pmax"]
    issues: Dict[str, list] = defaultdict(list)
    report: List[str] = []
    headlines = ad.get("headlines", [])
    long_headlines = ad.get("long_headlines", [])
    descriptions = ad.get("descriptions", [])
    short_desc = ad.get("short_description", "")

    if len(headlines) < spec["headline_count_min"]:
        issues["count_too_few"].append(f"Need >= {spec['headline_count_min']} headlines, got {len(headlines)}")
    if len(headlines) > spec["headline_count_max"]:
        issues["count_too_many"].append(f"Max {spec['headline_count_max']} headlines, got {len(headlines)}")
    if len(descriptions) < spec["description_count_min"]:
        issues["count_too_few"].append(f"Need >= {spec['description_count_min']} descriptions, got {len(descriptions)}")

    _validate_text_list("Headline", headlines, spec["headline_max"], report, issues)
    _validate_text_list("Long headline", long_headlines, spec["long_headline_max"], report, issues)
    _validate_text_list("Description", descriptions, spec["description_max"], report, issues)
    if short_desc:
        _validate_text_list("Short description", [short_desc], spec["short_description_max"], report, issues)

    return report, dict(issues)


def validate(ad: Dict) -> Tuple[List[str], Dict[str, list]]:
    t = ad.get("type", "rsa").lower()
    if t == "pmax":
        return validate_pmax(ad)
    return validate_rsa(ad)


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------

LABELS = {
    "char_over_limit": "Over character limit",
    "all_caps": "ALL CAPS words",
    "excessive_punctuation": "Excessive punctuation",
    "trademark_mention": "Trademarked term (policy review)",
    "prohibited_phrase": "Prohibited / superlative phrase",
    "suspicious_claim": "Suspicious claim (likely disapproval)",
    "count_too_few": "Too few assets",
    "count_too_many": "Too many assets",
}


def format_report(ad: Dict, report: List[str], issues: Dict[str, list]) -> str:
    spec = SPECS.get(ad.get("type", "rsa").lower(), SPECS["rsa"])
    s = score(issues)
    grade = "Excellent" if s >= 85 else "Needs work" if s >= 60 else "High risk"
    lines = ["", "=" * 62, f"{spec['name']}  |  Score: {s}/100  ({grade})", "=" * 62]
    lines.append("\nAsset checks:")
    lines.extend(report)
    if issues:
        lines.append("\nIssues:")
        for cat, items in issues.items():
            lines.append(f"  - {LABELS.get(cat, cat)}: {', '.join(str(i) for i in items)}")
    else:
        lines.append("\nNo limit or policy issues found.")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Sample data
# ---------------------------------------------------------------------------

SAMPLE = [
    {
        "type": "rsa",
        "headlines": [
            "Cut Reporting Time by 80%",
            "Automated Reports, Zero Effort Now",
            "Try Free for 14 Days",
            "GUARANTEED Results, Try Now!!!",
            "Built for Growth Teams",
            "See Your KPIs at a Glance",
        ],
        "descriptions": [
            "Connect your tools, set your KPIs, and let the platform handle weekly reports. Free trial.",
            "Stop wasting Mondays on spreadsheets. Automated reports your team actually reads.",
        ],
        "path1": "reporting", "path2": "free",
        "final_url": "https://example.com/reporting",
    },
    {
        "type": "pmax",
        "headlines": ["Run Projects in One Place", "Save 8 Hours a Week", "Free 14-Day Trial"],
        "long_headlines": ["The project management platform busy teams actually use every day"],
        "descriptions": [
            "Plan, track, and ship work from a single workspace. Start your free trial today.",
            "Connect your tools and run every project without the spreadsheet chaos.",
        ],
        "short_description": "Plan, track, ship. Start free.",
    },
]


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def load_ads(args) -> List[Dict]:
    if args.file:
        with open(args.file) as f:
            data = json.load(f)
        return data if isinstance(data, list) else [data]
    if args.demo:
        return SAMPLE
    if not sys.stdin.isatty():
        raw = sys.stdin.read().strip()
        if raw:
            data = json.loads(raw)
            return data if isinstance(data, list) else [data]
    return SAMPLE


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate Google Ads RSA and Performance Max copy against limits and policy."
    )
    parser.add_argument("--file", help="JSON file with one ad object or a list.")
    parser.add_argument("--demo", action="store_true", help="Run with embedded sample assets.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    args = parser.parse_args()

    ads = load_ads(args)

    results = []
    for ad in ads:
        report, issues = validate(ad)
        results.append({
            "type": ad.get("type", "rsa"),
            "score": score(issues),
            "issues": issues,
            "passed": score(issues) >= 70,
            "report": report,
        })

    if args.json:
        print(json.dumps(results, indent=2))
        return

    for ad, res in zip(ads, results):
        print(format_report(ad, res["report"], res["issues"]))
    passed = sum(1 for r in results if r["passed"])
    avg = sum(r["score"] for r in results) / len(results) if results else 0
    print(f"\nSummary: {passed}/{len(results)} assets passed (avg {avg:.0f}/100)")


if __name__ == "__main__":
    main()

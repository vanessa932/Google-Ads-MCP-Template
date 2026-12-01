#!/usr/bin/env python3
"""budget_mix_optimizer.py - constrained budget allocation across Google Ads campaigns.

For each campaign it computes the efficiency the next dollar buys - effective ROAS
(conversion value / spend, optionally LTV-adjusted) and CPA - then recommends how to
split a fixed budget across campaigns to maximise conversion value, subject to hard
constraints (a floor on brand/defensive spend, a ceiling on any single campaign's
concentration). It also runs a sensitivity table: what happens if CPCs rise, if a
campaign's CVR drops, or if Smart Bidding under-delivers during learning.

Stdlib-only. Deterministic. No external solver - a discrete grid search over feasible
mixes (5% steps), which is sufficient for the 2-8 campaign problems this is built for.

Usage:
    python3 budget_mix_optimizer.py --demo
    python3 budget_mix_optimizer.py --input mix.json --json
    python3 budget_mix_optimizer.py --input mix.json --output markdown
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

# Account profiles tune the LTV multiplier (lifetime value / first-order value)
# and the target ROAS floor a campaign must clear to be worth its budget.
PROFILES = {
    "ecommerce": {"ltv_multiplier": 1.6, "roas_floor": 3.0},
    "leadgen": {"ltv_multiplier": 3.0, "roas_floor": 1.5},
    "saas": {"ltv_multiplier": 3.5, "roas_floor": 1.2},
    "high-ticket": {"ltv_multiplier": 1.3, "roas_floor": 4.0},
    "subscription": {"ltv_multiplier": 4.0, "roas_floor": 1.0},
}


def _num(v: Any, default: float = 0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def compute_campaign_metrics(c: dict, profile_cfg: dict) -> dict:
    name = c.get("name") or c.get("campaign", "unnamed")
    spend = _num(c.get("spend"))
    conv_value = _num(c.get("conversion_value") or c.get("revenue"))
    conversions = _num(c.get("conversions"))
    # Share of conversion value from new customers (LTV applies only to these).
    new_share = _num(c.get("new_customer_share"), 1.0)

    if spend <= 0:
        return {"name": name, "error": "spend must be > 0"}

    roas = conv_value / spend
    cpa = (spend / conversions) if conversions > 0 else float("inf")

    # Effective ROAS rewards campaigns that bring repeatable customers.
    ltv_mult = profile_cfg["ltv_multiplier"]
    effective_roas = roas * (new_share * ltv_mult + (1 - new_share))

    floor = profile_cfg["roas_floor"]
    return {
        "name": name,
        "spend": spend,
        "conversion_value": conv_value,
        "conversions": conversions,
        "roas": round(roas, 2),
        "cpa": round(cpa, 2) if cpa != float("inf") else None,
        "effective_roas": round(effective_roas, 2),
        "meets_floor": roas >= floor,
        "roas_floor": floor,
    }


def _is_brand(name: str) -> bool:
    n = name.lower()
    return any(t in n for t in ("brand", "defensive", "trademark"))


def optimize_mix(metrics: list, constraints: dict) -> dict:
    """Discrete grid search over budget shares (5% steps) maximising weighted ROAS."""
    n = len(metrics)
    if n == 0:
        return {"error": "no campaigns provided"}

    min_brand = _num(constraints.get("min_brand_pct"), 0)
    max_conc = _num(constraints.get("max_campaign_concentration_pct"), 100)

    best_score = -1.0
    best_mix = None
    step = 5

    def gen(remaining: int, slots: int):
        if slots == 1:
            yield (remaining,)
            return
        for v in range(0, remaining + 1, step):
            for tail in gen(remaining - v, slots - 1):
                yield (v,) + tail

    for mix in gen(100, n):
        brand_share = sum(mix[i] for i, m in enumerate(metrics) if _is_brand(m["name"]))
        if brand_share < min_brand:
            continue
        if max(mix) > max_conc:
            continue
        # Maximise budget-weighted effective ROAS.
        score = sum(mix[i] * metrics[i].get("effective_roas", 0) for i in range(n))
        if score > best_score:
            best_score = score
            best_mix = mix

    if best_mix is None:
        return {"error": "no feasible mix under the given constraints"}
    return {
        "best_mix_pct": {metrics[i]["name"]: best_mix[i] for i in range(n)},
        "score": round(best_score, 2),
    }


def sensitivity_scenarios(campaigns: list, profile_cfg: dict, constraints: dict) -> list:
    """Re-run the optimisation under perturbed inputs."""
    scenarios = []

    def perturb(fn, label):
        perturbed = []
        for c in campaigns:
            cc = dict(c)
            fn(cc)
            perturbed.append(cc)
        ms = [compute_campaign_metrics(c, profile_cfg) for c in perturbed]
        ms = [m for m in ms if "error" not in m]
        opt = optimize_mix(ms, constraints)
        scenarios.append({"scenario": label, "mix": opt.get("best_mix_pct"), "note": opt.get("error")})

    def cpc_up(c):
        # Higher CPCs at the same budget buy fewer clicks -> less value (model -15%).
        c["conversion_value"] = _num(c.get("conversion_value") or c.get("revenue")) * 0.85

    def non_brand_cvr_drop(c):
        if not _is_brand(c.get("name") or c.get("campaign", "")):
            c["conversion_value"] = _num(c.get("conversion_value") or c.get("revenue")) * 0.85

    def learning_underdelivery(c):
        c["conversion_value"] = _num(c.get("conversion_value") or c.get("revenue")) * 0.80

    perturb(cpc_up, "CPCs +15% (value -15%)")
    perturb(non_brand_cvr_drop, "Non-brand CVR -15%")
    perturb(learning_underdelivery, "Smart Bidding learning -20%")
    return scenarios


def render_markdown(report: dict, profile: str) -> str:
    lines = [
        f"# Google Ads Budget Allocation - profile: `{profile}`",
        "",
        "## Per-campaign efficiency",
        "| Campaign | Spend | Conv value | ROAS | Eff ROAS | CPA | Clears floor? |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for m in report["metrics"]:
        if "error" in m:
            lines.append(f"| {m['name']} | - | - | - | - | - | ERROR: {m['error']} |")
            continue
        cpa = f"${m['cpa']:,.0f}" if m["cpa"] is not None else "-"
        bar = "YES" if m["meets_floor"] else "NO"
        lines.append(
            f"| {m['name']} | ${m['spend']:,.0f} | ${m['conversion_value']:,.0f} | "
            f"{m['roas']:.2f}x | {m['effective_roas']:.2f}x | {cpa} | {bar} |"
        )
    lines.append("")

    if "best_mix" in report and report["best_mix"].get("best_mix_pct"):
        lines += ["## Recommended budget split (subject to constraints)",
                  "| Campaign | Recommended share |", "|---|---:|"]
        for k, v in report["best_mix"]["best_mix_pct"].items():
            lines.append(f"| {k} | {v}% |")
        lines.append("")
    elif "best_mix" in report and report["best_mix"].get("error"):
        lines += ["## Budget split", f"**{report['best_mix']['error']}**", ""]

    if report.get("sensitivity"):
        lines += ["## Sensitivity scenarios", "| Scenario | Recommended split |", "|---|---|"]
        for s in report["sensitivity"]:
            if s.get("mix"):
                mix_str = ", ".join(f"{k}: {v}%" for k, v in s["mix"].items())
                lines.append(f"| {s['scenario']} | {mix_str} |")
            else:
                lines.append(f"| {s['scenario']} | {s.get('note') or 'no feasible mix'} |")
        lines.append("")

    lines += [
        "## Notes",
        f"- Profile `{profile}` ROAS floor: {PROFILES[profile]['roas_floor']:.1f}x; "
        f"LTV multiplier: {PROFILES[profile]['ltv_multiplier']:.1f}x.",
        "- Optimiser maximises budget-weighted effective ROAS in 5% steps.",
        "- Constraint floors and ceilings are HARD - infeasible mixes are reported as errors.",
        "- Re-allocate gradually (20-30% budget moves) so Smart Bidding does not re-enter learning.",
    ]
    return "\n".join(lines)


DEMO = {
    "profile": "ecommerce",
    "campaigns": [
        {"name": "Brand Search", "spend": 4000, "conversion_value": 52000, "conversions": 380, "new_customer_share": 0.4},
        {"name": "Shopping - Core", "spend": 22000, "conversion_value": 79000, "conversions": 760, "new_customer_share": 0.75},
        {"name": "Performance Max", "spend": 31000, "conversion_value": 71000, "conversions": 590, "new_customer_share": 0.8},
        {"name": "Generic Search", "spend": 16000, "conversion_value": 38000, "conversions": 300, "new_customer_share": 0.9},
    ],
    "constraints": {"min_brand_pct": 10, "max_campaign_concentration_pct": 50},
}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input")
    ap.add_argument("--output", choices=["json", "markdown"], default="markdown")
    ap.add_argument("--profile", choices=list(PROFILES.keys()), default="ecommerce")
    ap.add_argument("--demo", action="store_true", help="Run with built-in demo data")
    ap.add_argument("--json", action="store_true", help="Shortcut for --output json")
    args = ap.parse_args()

    if args.demo:
        payload = DEMO
    elif args.input:
        with open(args.input) as f:
            payload = json.load(f)
    else:
        payload = DEMO
        print("No input provided - running in demo mode.\n", file=sys.stderr)

    profile = payload.get("profile", args.profile)
    if profile not in PROFILES:
        print(f"Unknown profile: {profile}", file=sys.stderr)
        return 2
    profile_cfg = PROFILES[profile]

    campaigns = payload.get("campaigns", [])
    constraints = payload.get("constraints", {}) or {}

    metrics = [compute_campaign_metrics(c, profile_cfg) for c in campaigns]
    valid = [m for m in metrics if "error" not in m]
    best = optimize_mix(valid, constraints)
    sens = sensitivity_scenarios(campaigns, profile_cfg, constraints) if campaigns else []

    report = {"profile": profile, "metrics": metrics, "best_mix": best, "sensitivity": sens}

    if args.json or args.output == "json":
        print(json.dumps(report, indent=2))
    else:
        print(render_markdown(report, profile))
    return 0


if __name__ == "__main__":
    sys.exit(main())

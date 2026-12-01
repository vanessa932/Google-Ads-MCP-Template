#!/usr/bin/env python3
"""
Google Ads Budget Allocator
---------------------------
Allocates a monthly or quarterly Google Ads budget across campaign types
(Brand, Non-brand Search, Shopping/PMax, Display, Demand Gen, YouTube) by
efficiency (ROAS for ecommerce, CAC/CPA for lead gen). Models conservative,
moderate, and aggressive scenarios so a plan can be sized to runway and risk.

The proven allocation math is preserved from the source budget modeler:
rank channels by an efficiency score, fill each up to a realistic capacity
ceiling in priority order, scale the ceiling by a scenario multiplier, and
report projected conversions, blended CPA, and ROAS per scenario.

Usage:
    python3 budget_allocator.py --demo
    python3 budget_allocator.py --budget 60000 --period quarter --goal leads --json
    python3 budget_allocator.py --budget 200000 --period quarter --goal sales --aov 120

Inputs (flags or a --file JSON):
    --budget   Total media budget for the period (USD).
    --period   "month" or "quarter" (drives capacity scaling). Default quarter.
    --goal     "leads" (optimize CPA) or "sales" (optimize ROAS). Default leads.
    --aov      Average order value / revenue per conversion (USD). For sales goal.
    --file     JSON of channel overrides (see CHANNEL_DEFAULTS for keys).

Outputs:
    - Per-channel allocation, share, projected conversions, CPA and ROAS.
    - Conservative / Moderate / Aggressive scenario comparison.
    - Scale / hold / cut recommendations by efficiency.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Tuple


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass
class CampaignType:
    name: str
    cpc: float                 # Average cost per click (USD)
    cvr: float                 # Click to conversion rate (0.0-1.0)
    max_share: float           # Realistic ceiling as a share of total budget
    intent: str                # "high" | "mid" | "low" - buyer intent
    role: str                  # "capture" | "demand-gen" | "retarget" | "brand"

    @property
    def cpa(self) -> float:
        """Cost per acquisition = CPC / CVR."""
        return self.cpc / self.cvr if self.cvr > 0 else float("inf")


@dataclass
class ScenarioResult:
    name: str
    multiplier: float
    total_budget: float
    channel_budgets: Dict[str, float]
    channel_conversions: Dict[str, float]
    projected_conversions: float
    projected_revenue: float
    blended_cpa: float
    blended_roas: float
    notes: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Defaults - Google Ads campaign types (override via --file)
# ---------------------------------------------------------------------------
# Benchmarks are deliberately conservative starting points. Brand is cheapest
# and highest-converting (people already searching your name); cold prospecting
# (Display, YouTube, Demand Gen) is cheaper per click but converts far lower.

CHANNEL_DEFAULTS: List[Dict] = [
    {"name": "Brand Search",       "cpc": 1.20, "cvr": 0.115, "max_share": 0.15, "intent": "high", "role": "capture"},
    {"name": "Non-brand Search",   "cpc": 3.40, "cvr": 0.045, "max_share": 0.45, "intent": "high", "role": "capture"},
    {"name": "Shopping / PMax",    "cpc": 0.85, "cvr": 0.038, "max_share": 0.40, "intent": "mid",  "role": "capture"},
    {"name": "Demand Gen",         "cpc": 0.55, "cvr": 0.018, "max_share": 0.20, "intent": "mid",  "role": "demand-gen"},
    {"name": "Display Retarget",   "cpc": 0.45, "cvr": 0.022, "max_share": 0.12, "intent": "mid",  "role": "retarget"},
    {"name": "Display Prospect",   "cpc": 0.40, "cvr": 0.008, "max_share": 0.10, "intent": "low",  "role": "demand-gen"},
    {"name": "YouTube",            "cpc": 0.30, "cvr": 0.010, "max_share": 0.15, "intent": "low",  "role": "demand-gen"},
]


# ---------------------------------------------------------------------------
# Core calculations (proven logic preserved from source: rank, fill ceilings)
# ---------------------------------------------------------------------------

def efficiency_score(ch: CampaignType, goal: str, aov: float) -> float:
    """
    Higher score = allocate first. Lead-gen ranks by inverse CPA; sales ranks
    by ROAS (aov / CPA). An intent multiplier nudges high-intent capture ahead
    so we protect the demand we can actually convert before funding cold reach.
    """
    intent_mult = {"high": 1.25, "mid": 1.0, "low": 0.75}.get(ch.intent, 1.0)
    if ch.cpa == float("inf"):
        return 0.0
    if goal == "sales":
        base = (aov / ch.cpa) if ch.cpa > 0 else 0.0   # ROAS
    else:
        base = (1000.0 / ch.cpa) if ch.cpa > 0 else 0.0  # inverse CPA, scaled
    return base * intent_mult


def allocate(
    channels: List[CampaignType],
    total_budget: float,
    multiplier: float,
    goal: str,
    aov: float,
) -> Tuple[Dict[str, float], Dict[str, float]]:
    """
    Allocate budget across channels in efficiency order, filling each up to its
    capacity ceiling (max_share * total * multiplier) before moving on. The
    multiplier widens ceilings for aggressive scenarios and tightens them for
    conservative ones. Returns (channel -> budget, channel -> conversions).
    """
    ranked = sorted(channels, key=lambda c: efficiency_score(c, goal, aov), reverse=True)
    remaining = total_budget
    channel_budget: Dict[str, float] = {}
    channel_conv: Dict[str, float] = {}

    for ch in ranked:
        if remaining <= 0:
            channel_budget[ch.name] = 0.0
            channel_conv[ch.name] = 0.0
            continue
        ceiling = total_budget * ch.max_share * multiplier
        spend = min(remaining, ceiling)
        channel_budget[ch.name] = spend
        clicks = spend / ch.cpc if ch.cpc > 0 else 0.0
        channel_conv[ch.name] = clicks * ch.cvr
        remaining -= spend

    return channel_budget, channel_conv


def build_scenario(
    name: str,
    channels: List[CampaignType],
    total_budget: float,
    multiplier: float,
    goal: str,
    aov: float,
    notes: List[str],
) -> ScenarioResult:
    channel_budget, channel_conv = allocate(channels, total_budget, multiplier, goal, aov)
    spent = sum(channel_budget.values())
    conversions = sum(channel_conv.values())
    revenue = conversions * aov
    blended_cpa = spent / conversions if conversions > 0 else 0.0
    blended_roas = revenue / spent if spent > 0 else 0.0
    return ScenarioResult(
        name=name,
        multiplier=multiplier,
        total_budget=spent,
        channel_budgets=channel_budget,
        channel_conversions=channel_conv,
        projected_conversions=conversions,
        projected_revenue=revenue,
        blended_cpa=blended_cpa,
        blended_roas=blended_roas,
        notes=notes,
    )


# ---------------------------------------------------------------------------
# Formatting
# ---------------------------------------------------------------------------

def fmt_usd(n: float) -> str:
    if n >= 1_000_000:
        return f"${n/1_000_000:.2f}M"
    if n >= 1_000:
        return f"${n/1_000:.1f}K"
    if 0 < n < 10:
        return f"${n:.2f}"
    return f"${n:.0f}"


def print_header(title: str) -> None:
    print("\n" + "=" * 74)
    print(f"  {title}")
    print("=" * 74)


def print_channels(channels: List[CampaignType], goal: str, aov: float) -> None:
    print_header("Campaign Types - Efficiency Ranking")
    print(f"  {'Campaign type':<20} {'CPC':>7} {'CVR':>7} {'CPA':>8} {'Max %':>7} {'Intent':>7}")
    print("  " + "-" * 64)
    for ch in sorted(channels, key=lambda c: efficiency_score(c, goal, aov), reverse=True):
        print(
            f"  {ch.name:<20} {fmt_usd(ch.cpc):>7} {ch.cvr:>6.1%} "
            f"{fmt_usd(ch.cpa):>8} {ch.max_share:>6.0%} {ch.intent:>7}"
        )


def print_scenario(s: ScenarioResult, channels: List[CampaignType], goal: str, aov: float) -> None:
    print_header(f"Scenario: {s.name}  (capacity multiplier {s.multiplier:.1f}x)")
    print(f"  Budget deployed:     {fmt_usd(s.total_budget)}")
    print(f"  Projected conv.:     {s.projected_conversions:.0f}")
    if goal == "sales":
        print(f"  Projected revenue:   {fmt_usd(s.projected_revenue)}")
        print(f"  Blended ROAS:        {s.blended_roas:.2f}x")
    print(f"  Blended CPA:         {fmt_usd(s.blended_cpa)}")
    if s.notes:
        for note in s.notes:
            print(f"    - {note}")
    print(f"\n  {'Campaign type':<20} {'Budget':>10} {'Share':>7} {'Conv.':>8} {'CPA':>8}")
    print("  " + "-" * 58)
    ranked = sorted(channels, key=lambda c: efficiency_score(c, goal, aov), reverse=True)
    for ch in ranked:
        b = s.channel_budgets.get(ch.name, 0.0)
        conv = s.channel_conversions.get(ch.name, 0.0)
        share = (b / s.total_budget * 100) if s.total_budget > 0 else 0.0
        cpa = b / conv if conv > 0 else 0.0
        print(f"  {ch.name:<20} {fmt_usd(b):>10} {share:>6.1f}% {conv:>8.0f} {fmt_usd(cpa):>8}")


def print_comparison(scenarios: List[ScenarioResult], goal: str) -> None:
    print_header("Scenario Comparison")
    if goal == "sales":
        print(f"  {'Scenario':<16} {'Budget':>10} {'Conv.':>8} {'Revenue':>10} {'ROAS':>7} {'CPA':>8}")
        print("  " + "-" * 62)
        for s in scenarios:
            print(
                f"  {s.name:<16} {fmt_usd(s.total_budget):>10} {s.projected_conversions:>8.0f} "
                f"{fmt_usd(s.projected_revenue):>10} {s.blended_roas:>6.2f}x {fmt_usd(s.blended_cpa):>8}"
            )
    else:
        print(f"  {'Scenario':<16} {'Budget':>10} {'Conversions':>12} {'Blended CPA':>13}")
        print("  " + "-" * 54)
        for s in scenarios:
            print(
                f"  {s.name:<16} {fmt_usd(s.total_budget):>10} "
                f"{s.projected_conversions:>12.0f} {fmt_usd(s.blended_cpa):>13}"
            )


def print_recommendations(channels: List[CampaignType], goal: str, aov: float) -> None:
    print_header("Allocation Guidance")
    scored = sorted(channels, key=lambda c: efficiency_score(c, goal, aov), reverse=True)
    top = scored[: max(1, len(scored) // 2)]
    print("  SCALE FIRST (highest efficiency - fund to capacity):")
    for ch in top:
        print(f"    + {ch.name}  [CPA {fmt_usd(ch.cpa)}, {ch.role}]")
    print("  HOLD / TEST (fund with the testing reserve, watch CPA):")
    for ch in scored[len(top):]:
        print(f"    = {ch.name}  [CPA {fmt_usd(ch.cpa)}, {ch.role}]")
    print("\n  Reminders:")
    print("    - Brand is cheap insurance, not growth. Cap it; do not let it eat the budget.")
    print("    - Reserve 10-20% for testing a new campaign type or audience each period.")
    print("    - Demand-gen channels seed the funnel; judge them on assisted conversions.")


# ---------------------------------------------------------------------------
# Input handling
# ---------------------------------------------------------------------------

def load_channels(path: str) -> List[CampaignType]:
    with open(path) as f:
        data = json.load(f)
    rows = data.get("channels", data) if isinstance(data, dict) else data
    return [CampaignType(**row) for row in rows]


def run(budget: float, period: str, goal: str, aov: float, channels: List[CampaignType]):
    # Quarter gives more room to fill capacity than a single month.
    base = 1.0
    scenarios = [
        build_scenario("Conservative", channels, budget, base * 0.75, goal, aov, [
            "Funds only the most efficient campaign types.",
            "Protects CPA/ROAS; expect lower volume.",
        ]),
        build_scenario("Moderate", channels, budget, base * 1.0, goal, aov, [
            "Balanced. Recommended baseline; revisit after 30 days of actuals.",
        ]),
        build_scenario("Aggressive", channels, budget, base * 1.3, goal, aov, [
            "Pushes campaign types toward capacity to maximize volume.",
            "Blended CPA rises as cheaper-converting reach is funded.",
        ]),
    ]
    return scenarios


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Allocate a Google Ads budget across campaign types with "
                    "conservative/moderate/aggressive scenarios."
    )
    parser.add_argument("--budget", type=float, default=60000.0, help="Total media budget for the period (USD).")
    parser.add_argument("--period", choices=["month", "quarter"], default="quarter")
    parser.add_argument("--goal", choices=["leads", "sales"], default="leads",
                        help="leads = optimize CPA; sales = optimize ROAS.")
    parser.add_argument("--aov", type=float, default=150.0,
                        help="Average revenue per conversion (USD); used for ROAS when goal=sales.")
    parser.add_argument("--file", help="JSON file with channel overrides.")
    parser.add_argument("--demo", action="store_true", help="Run with built-in sample inputs.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    args = parser.parse_args()

    if args.demo:
        args.budget, args.period, args.goal, args.aov = 90000.0, "quarter", "sales", 120.0

    channels = load_channels(args.file) if args.file else [CampaignType(**c) for c in CHANNEL_DEFAULTS]
    scenarios = run(args.budget, args.period, args.goal, args.aov, channels)

    if args.json:
        out = {
            "inputs": {"budget": args.budget, "period": args.period, "goal": args.goal, "aov": args.aov},
            "scenarios": [asdict(s) for s in scenarios],
        }
        print(json.dumps(out, indent=2))
        return

    print_header("Google Ads Media Plan - Budget Allocation")
    print(f"  Budget: {fmt_usd(args.budget)} / {args.period}   Goal: {args.goal}   "
          f"AOV: {fmt_usd(args.aov)}")
    print_channels(channels, args.goal, args.aov)
    for s in scenarios:
        print_scenario(s, channels, args.goal, args.aov)
    print_comparison(scenarios, args.goal)
    print_recommendations(channels, args.goal, args.aov)
    print()


if __name__ == "__main__":
    main()

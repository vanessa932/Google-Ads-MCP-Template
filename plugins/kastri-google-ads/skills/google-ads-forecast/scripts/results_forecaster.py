#!/usr/bin/env python3
"""results_forecaster.py - 3-tier Google Ads results forecast with a disclosed assumption block.

Input: JSON describing campaign lines (planned spend, expected CPC, expected
conversion rate, value per conversion), optional historical conversion rates
(last 30 days and last 12 months) used to blend a defensible rate, and a target
period. Output: three result numbers per the funnel - WORST (conservative),
LIKELY (blended), BEST (optimistic) - for clicks, conversions and conversion
value, a blended-conversion rate per line, and a coverage ratio against a goal.

A forecast without disclosed assumptions is theatre, so the assumption block
(conversion window weighting, variance bands, blended rates applied) is printed
every run and is non-optional.

Deterministic. No LLM calls. No third-party deps.

Usage:
    results_forecaster.py --input plan.json --profile ecommerce --output markdown
    results_forecaster.py --demo
    results_forecaster.py --demo --json
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from typing import Any

# Account profiles: default conversion-rate prior when a line has no history,
# and the +/- variance band applied to build the worst/best tiers.
PROFILES: dict[str, dict[str, float]] = {
    "ecommerce": {"cvr_prior": 0.030, "variance": 0.25},
    "leadgen": {"cvr_prior": 0.060, "variance": 0.30},
    "saas": {"cvr_prior": 0.040, "variance": 0.30},
    "high-ticket": {"cvr_prior": 0.020, "variance": 0.35},
    "local-services": {"cvr_prior": 0.080, "variance": 0.30},
}

# Conversion-window weighting: blend recent (last 30d) and long-run (last 12mo).
W_RECENT = 0.70
W_LONGRUN = 0.30


@dataclass
class LineConversion:
    line: str
    cvr: float
    window: str  # "blended", "recent", "longrun", "profile_prior", or "stated"
    rationale: str = ""


@dataclass
class LineForecast:
    line: str
    spend: float
    cpc: float
    clicks: float
    cvr: float
    value_per_conv: float
    conv_worst: float
    conv_likely: float
    conv_best: float
    value_worst: float
    value_likely: float
    value_best: float


@dataclass
class ForecastResult:
    clicks_total: float
    conv_worst: float
    conv_likely: float
    conv_best: float
    value_worst: float
    value_likely: float
    value_best: float
    coverage_ratio: float
    spread_pct: float  # variance between best and worst, relative to likely
    assumptions: dict[str, Any]
    line_conversions: list[LineConversion]
    line_forecasts: list[LineForecast]
    warnings: list[str] = field(default_factory=list)


def _num(v: Any, default: float = 0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def blend_cvr(line: dict, hist: dict, profile: str) -> LineConversion:
    """Resolve a blended conversion rate for a line with the source surfaced."""
    name = str(line.get("line") or line.get("name") or line.get("campaign") or "line")

    stated = line.get("cvr")
    if stated is not None:
        return LineConversion(name, float(stated), "stated",
                              f"Used stated CVR ({float(stated):.2%}).")

    recent = (hist.get("cvr_last_30d") or {}).get(name)
    longrun = (hist.get("cvr_last_12mo") or {}).get(name)

    if recent is not None and longrun is not None:
        rate = W_RECENT * float(recent) + W_LONGRUN * float(longrun)
        return LineConversion(
            name, rate, "blended",
            f"Blended {W_RECENT:.0%} last-30d ({float(recent):.2%}) + "
            f"{W_LONGRUN:.0%} last-12mo ({float(longrun):.2%}).",
        )
    if recent is not None:
        return LineConversion(name, float(recent), "recent",
                              f"Only last-30d available ({float(recent):.2%}).")
    if longrun is not None:
        return LineConversion(name, float(longrun), "longrun",
                              f"Only last-12mo available ({float(longrun):.2%}).")
    prior = PROFILES.get(profile, PROFILES["ecommerce"])["cvr_prior"]
    return LineConversion(name, prior, "profile_prior",
                          f"No history; using '{profile}' profile prior ({prior:.2%}).")


def compute_forecast(ctx: dict[str, Any], profile: str) -> ForecastResult:
    lines = ctx.get("lines") or ctx.get("campaigns") or []
    hist = ctx.get("historical_conversion") or {}
    goal = _num(ctx.get("goal_conversion_value") or ctx.get("goal_value"))
    variance = PROFILES.get(profile, PROFILES["ecommerce"])["variance"]

    line_convs = [blend_cvr(l, hist, profile) for l in lines]
    cvr_map = {lc.line: lc for lc in line_convs}

    clicks_total = 0.0
    conv_w = conv_l = conv_b = 0.0
    val_w = val_l = val_b = 0.0
    line_fcasts: list[LineForecast] = []
    warnings: list[str] = []

    for l in lines:
        name = str(l.get("line") or l.get("name") or l.get("campaign") or "line")
        spend = _num(l.get("spend"))
        cpc = _num(l.get("cpc"), 1.0) or 1.0
        clicks = _num(l.get("clicks")) or (spend / cpc if cpc > 0 else 0.0)
        vpc = _num(l.get("value_per_conv") or l.get("aov") or l.get("value_per_conversion"))

        lc = cvr_map.get(name)
        cvr = lc.cvr if lc else PROFILES.get(profile, PROFILES["ecommerce"])["cvr_prior"]

        # Worst/best tiers apply the variance band to BOTH the conversion rate and,
        # via clicks, to CPC drift - the dominant sources of plan error.
        cvr_lo = cvr * (1 - variance)
        cvr_hi = cvr * (1 + variance)
        clicks_lo = clicks * (1 - variance)
        clicks_hi = clicks * (1 + variance)

        cw = clicks_lo * cvr_lo
        cl = clicks * cvr
        cb = clicks_hi * cvr_hi
        vw, vl, vb = cw * vpc, cl * vpc, cb * vpc

        clicks_total += clicks
        conv_w += cw; conv_l += cl; conv_b += cb
        val_w += vw; val_l += vl; val_b += vb

        line_fcasts.append(LineForecast(
            line=name, spend=spend, cpc=cpc, clicks=clicks, cvr=cvr,
            value_per_conv=vpc,
            conv_worst=cw, conv_likely=cl, conv_best=cb,
            value_worst=vw, value_likely=vl, value_best=vb,
        ))

    coverage = (val_l / goal) if goal > 0 else 0.0
    if goal > 0 and coverage < 1.0:
        warnings.append(
            f"Likely conversion value (${val_l:,.0f}) covers only {coverage:.0%} of the "
            f"${goal:,.0f} goal. Raise budget, improve CVR, or lower the goal."
        )
    spread = ((val_b - val_w) / val_l * 100.0) if val_l > 0 else 0.0
    if spread > 80:
        warnings.append(
            f"Best-to-worst spread is {spread:.0f}% of the likely case - the plan is "
            f"high-variance. Treat the LIKELY number as soft until the learning period ends."
        )

    assumptions = {
        "profile": profile,
        "conversion_window_weighting": f"{W_RECENT:.0%} last-30d + {W_LONGRUN:.0%} last-12mo (blended when both present)",
        "variance_band": f"+/-{variance:.0%} applied to conversion rate and click volume for worst/best tiers",
        "tier_definitions": {
            "worst": "clicks x (1 - variance) and CVR x (1 - variance)",
            "likely": "planned clicks x blended CVR",
            "best": "clicks x (1 + variance) and CVR x (1 + variance)",
        },
        "cvr_applied": [
            {"line": lc.line, "cvr": round(lc.cvr, 4), "window": lc.window, "rationale": lc.rationale}
            for lc in line_convs
        ],
        "data_window_disclosed": True,
        "learning_period_note": "First 1-2 weeks after a budget or bid-strategy change are unreliable; exclude from actuals-vs-forecast comparison.",
    }

    return ForecastResult(
        clicks_total=clicks_total,
        conv_worst=conv_w, conv_likely=conv_l, conv_best=conv_b,
        value_worst=val_w, value_likely=val_l, value_best=val_b,
        coverage_ratio=coverage, spread_pct=spread,
        assumptions=assumptions, line_conversions=line_convs,
        line_forecasts=line_fcasts, warnings=warnings,
    )


def render_markdown(r: ForecastResult, ctx: dict[str, Any], profile: str) -> str:
    L: list[str] = []
    target = ctx.get("target_period", "next period")
    goal = _num(ctx.get("goal_conversion_value") or ctx.get("goal_value"))
    L.append("# Google Ads Results Forecast - 3-Tier")
    L.append("")
    L.append(f"**Profile:** `{profile}`  -  **Target period:** {target}")
    L.append(f"**Lines forecast:** {len(r.line_forecasts)}  -  **Total clicks:** {r.clicks_total:,.0f}")
    L.append("")
    L.append("## Three numbers")
    L.append("")
    L.append("| Tier | Conversions | Conversion value | Notes |")
    L.append("|---|---:|---:|---|")
    L.append(f"| **Worst** | {r.conv_worst:,.0f} | ${r.value_worst:,.0f} | Down-variance on clicks and CVR |")
    L.append(f"| **Likely** | {r.conv_likely:,.0f} | ${r.value_likely:,.0f} | Planned clicks x blended CVR |")
    L.append(f"| **Best** | {r.conv_best:,.0f} | ${r.value_best:,.0f} | Up-variance on clicks and CVR |")
    L.append("")
    if goal > 0:
        L.append(f"**Goal coverage (likely vs ${goal:,.0f} goal):** {r.coverage_ratio:.0%}")
    L.append(f"**Best-to-worst spread:** {r.spread_pct:.0f}% of the likely case")
    L.append("")
    L.append("## Assumption block (NON-OPTIONAL - present this with the forecast)")
    L.append("")
    L.append(f"- **Profile:** `{r.assumptions['profile']}`")
    L.append(f"- **Conversion-window weighting:** {r.assumptions['conversion_window_weighting']}")
    L.append(f"- **Variance band:** {r.assumptions['variance_band']}")
    L.append(f"- **Learning period:** {r.assumptions['learning_period_note']}")
    L.append("")
    L.append("### Conversion rates applied")
    L.append("")
    L.append("| Line | CVR | Source | Rationale |")
    L.append("|---|---:|---|---|")
    for lc in r.line_conversions:
        L.append(f"| {lc.line} | {lc.cvr:.2%} | {lc.window} | {lc.rationale} |")
    L.append("")
    if r.warnings:
        L.append("## Warnings")
        for w in r.warnings:
            L.append(f"- {w}")
        L.append("")
    L.append("## Per-line forecast (likely)")
    L.append("")
    L.append("| Line | Spend | CPC | Clicks | CVR | Conv | Value |")
    L.append("|---|---:|---:|---:|---:|---:|---:|")
    for f in r.line_forecasts:
        L.append(
            f"| {f.line} | ${f.spend:,.0f} | ${f.cpc:.2f} | {f.clicks:,.0f} | "
            f"{f.cvr:.2%} | {f.conv_likely:,.0f} | ${f.value_likely:,.0f} |"
        )
    return "\n".join(L)


def demo_context() -> dict[str, Any]:
    return {
        "target_period": "Q4 (Oct-Dec)",
        "goal_conversion_value": 600000,
        "lines": [
            {"line": "Brand Search", "spend": 5000, "cpc": 0.90, "value_per_conv": 140},
            {"line": "Shopping - Core", "spend": 28000, "cpc": 0.65, "value_per_conv": 95},
            {"line": "Performance Max", "spend": 34000, "cpc": 0.55, "value_per_conv": 110},
            {"line": "Generic Search", "spend": 18000, "cpc": 1.80, "value_per_conv": 120},
        ],
        "historical_conversion": {
            "cvr_last_30d": {"Brand Search": 0.090, "Shopping - Core": 0.028,
                             "Performance Max": 0.035, "Generic Search": 0.022},
            "cvr_last_12mo": {"Brand Search": 0.082, "Shopping - Core": 0.031,
                              "Performance Max": 0.030, "Generic Search": 0.025},
        },
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--input", help="Path to forecast-plan JSON.")
    p.add_argument("--profile", default="ecommerce", choices=list(PROFILES.keys()),
                   help="Account profile for CVR priors and variance bands.")
    p.add_argument("--output", default="markdown", choices=["markdown", "json"])
    p.add_argument("--demo", action="store_true", help="Run with the built-in demo plan.")
    p.add_argument("--json", action="store_true", help="Shortcut for --output json.")
    args = p.parse_args(argv)

    if args.demo:
        ctx = demo_context()
    elif args.input:
        with open(args.input) as f:
            ctx = json.load(f)
    else:
        ctx = demo_context()
        print("No input provided - running in demo mode.\n", file=sys.stderr)

    result = compute_forecast(ctx, args.profile)
    if args.json or args.output == "json":
        out = {
            "profile": args.profile,
            "clicks_total": round(result.clicks_total, 1),
            "conversions": {"worst": round(result.conv_worst, 1),
                            "likely": round(result.conv_likely, 1),
                            "best": round(result.conv_best, 1)},
            "conversion_value": {"worst": round(result.value_worst, 2),
                                 "likely": round(result.value_likely, 2),
                                 "best": round(result.value_best, 2)},
            "coverage_ratio": round(result.coverage_ratio, 3),
            "spread_pct": round(result.spread_pct, 1),
            "assumptions": result.assumptions,
            "warnings": result.warnings,
        }
        print(json.dumps(out, indent=2))
    else:
        print(render_markdown(result, ctx, args.profile))
    return 0


if __name__ == "__main__":
    sys.exit(main())

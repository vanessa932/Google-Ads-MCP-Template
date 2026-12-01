#!/usr/bin/env python3
"""
research_brief.py -- Google Ads market and advertiser research brief scaffold.

Turns a few inputs (brand or url, vertical, geo, goal) into a structured,
prioritized research brief BEFORE any campaign is built. It produces:

  1. A prioritized web-search query list (what to actually go search)
  2. An ICP / persona table skeleton (who you are buying clicks from)
  3. A demand / SERP-landscape checklist (how the auction and SERP look)
  4. Audience-signal hypotheses mapped to Google Ads audience types
  5. Offer / angle hypotheses to test in ads and landing pages

Runs standalone (no network, stdlib only). Pass --findings to fold in a JSON
file of what you discovered so the brief is partly filled instead of blank.

Usage:
    python3 research_brief.py --demo
    python3 research_brief.py --demo --json
    python3 research_brief.py --brand Acme --url acme.com --vertical "project management SaaS" --geo "US" --goal leads
    python3 research_brief.py --brand Acme --vertical "PM SaaS" --findings findings.json

findings.json (all keys optional):
    {
      "competitors": ["Asana", "Monday"],
      "personas": [
        {"name": "Ops lead", "trigger": "scaling team chaos", "objection": "switching cost"}
      ],
      "demand_notes": "high commercial intent on 'best ... software'",
      "audience_signals": ["visited /pricing", "uses Slack"],
      "offers": ["14-day free trial", "free migration"]
    }
"""

import argparse
import json
import sys


# ---------------------------------------------------------------------------
# Web-search query list -- prioritized, with the reason WHY each matters
# ---------------------------------------------------------------------------

def build_query_list(brand, url, vertical, geo, competitors):
    """Prioritized search queries. P1 = run first, highest decision value."""
    geo_tag = f" {geo}" if geo and geo.lower() not in ("global", "worldwide") else ""
    q = []

    def add(priority, query, why):
        q.append({"priority": priority, "query": query, "why": why})

    # P1 -- demand and intent: do people search for this, and how do they phrase it?
    add("P1", f"best {vertical} software{geo_tag}",
        "Confirm commercial-intent demand exists and capture the phrasing buyers use.")
    add("P1", f"{vertical} pricing",
        "Pricing queries are bottom-funnel; reveal how prospects evaluate and what to answer in ads.")
    add("P1", f"{vertical} vs",
        "Comparison demand signals an active, conquestable market and surfaces the real competitor set.")

    # P1 -- the advertiser itself
    if brand:
        add("P1", f"{brand} reviews",
            "Understand current reputation and objections you must pre-empt in ad copy and LPs.")
    if url:
        add("P2", f"site:{url} pricing OR plans OR features",
            "Inventory the offer and proof points you actually have to advertise.")

    # P2 -- competitor / SERP landscape
    add("P2", f"{vertical} software{geo_tag}",
        "See who is bidding and ranking; these are the ads and SERP you compete against.")
    for c in competitors[:4]:
        add("P2", f"{c} alternative",
            f"Map conquesting demand around {c} and the switching pains people voice.")

    # P2 -- audience and where they hang out
    add("P2", f"{vertical} reddit",
        "Mine real language, pains, and objections from buyers in their own words.")
    add("P2", f"best {vertical} for [segment]",
        "Find the high-value sub-segments worth a dedicated ad group and angle.")

    # P3 -- pricing / objection / seasonality color
    add("P3", f"{vertical} how much does it cost",
        "Quantify price expectations to qualify clicks and set bidding aggressiveness.")
    add("P3", f"{vertical} for small business OR enterprise{geo_tag}",
        "Separate SMB vs enterprise intent so you do not blend two different auctions.")
    add("P3", f"free {vertical} OR {vertical} free trial",
        "Gauge how much demand is price-shopping or trial-seeking vs ready to buy.")
    return q


# ---------------------------------------------------------------------------
# ICP / persona skeleton
# ---------------------------------------------------------------------------

PERSONA_FIELDS = ["name", "role", "trigger", "primary_pain", "objection",
                  "search_phrasing", "value_to_you"]


def build_personas(supplied):
    """Return 2-3 persona rows; fill from supplied findings, leave TODO otherwise."""
    rows = []
    for p in (supplied or [])[:5]:
        rows.append({f: p.get(f, "TODO") for f in PERSONA_FIELDS})
    while len(rows) < 2:
        idx = len(rows) + 1
        rows.append({f: f"TODO persona {idx}" for f in PERSONA_FIELDS})
    return rows


# ---------------------------------------------------------------------------
# Demand / SERP-landscape checklist
# ---------------------------------------------------------------------------

DEMAND_CHECKLIST = [
    ("Search volume", "Is there meaningful monthly volume on the core commercial terms, or is this a demand-creation problem?"),
    ("Intent mix", "What share of demand is transactional vs informational? Informational-heavy means longer payback."),
    ("Competition density", "How many advertisers show on the money terms? Dense auctions mean higher CPCs and a stronger USP requirement."),
    ("SERP features", "Do shopping units, local packs, or AI overviews compress the paid real estate?"),
    ("Brand vs nonbrand", "Is your brand already searched? Brand defense may be cheap, fast wins."),
    ("Seasonality", "Are there demand spikes (e.g. tax season, Q4) that should shape budget pacing?"),
    ("Geo concentration", "Where is demand densest? Concentrate budget before expanding geo."),
    ("Conversion path", "What is the likely conversion action and lag? Affects bidding strategy and attribution window."),
]


# ---------------------------------------------------------------------------
# Audience-signal hypotheses -> Google audience types
# ---------------------------------------------------------------------------

def build_audience_hypotheses(vertical, supplied_signals):
    """Map plausible signals to the Google Ads audience type that captures them."""
    hyp = [
        {"signal": f"Actively researching {vertical}",
         "google_audience": "In-market",
         "use": "Layer on Search in observation, target on Display/Demand Gen prospecting."},
        {"signal": "Recently searched competitor and category terms",
         "google_audience": "Custom segment (custom intent)",
         "use": "Build from your converting keywords and competitor terms for Display/YouTube prospecting."},
        {"signal": "Visited your site or pricing page but did not convert",
         "google_audience": "Your data segment (remarketing) / RLSA",
         "use": "Bid up on Search (RLSA), retarget on Display/Demand Gen; exclude recent converters."},
        {"signal": "Existing customers and known leads (CRM)",
         "google_audience": "Customer Match",
         "use": "Upsell, brand defense bid-ups, and seed for Lookalike-style expansion."},
        {"signal": "Broad interest / lifestyle fit for the category",
         "google_audience": "Affinity",
         "use": "Upper-funnel awareness only; keep off pure conversion Search budgets."},
        {"signal": "Major life or business event (move, new role, new company stage)",
         "google_audience": "Life events / Detailed demographics",
         "use": "Trigger-based prospecting where the event predicts need."},
    ]
    for s in (supplied_signals or []):
        hyp.append({"signal": s, "google_audience": "TODO map",
                    "use": "Classify this observed signal to an audience type and a campaign role."})
    return hyp


# ---------------------------------------------------------------------------
# Offer / angle hypotheses
# ---------------------------------------------------------------------------

def build_offer_hypotheses(vertical, goal, supplied_offers):
    angles = [
        {"angle": "Outcome / time-to-value", "hypothesis": f"Lead with the result {vertical} delivers, not features.",
         "test": "RSA headline: result + timeframe vs feature-led control."},
        {"angle": "Risk reversal", "hypothesis": "Free trial / migration / no card removes the switching barrier.",
         "test": "Trial-offer extension and headline vs no-offer control."},
        {"angle": "Differentiation / USP", "hypothesis": "Name the one thing competitors cannot claim.",
         "test": "USP headline vs generic category headline."},
        {"angle": "Segment fit", "hypothesis": "Speak to the highest-value segment by name.",
         "test": "Segment-specific ad group + LP vs generic."},
        {"angle": "Social proof", "hypothesis": "Volume or named logos lower perceived risk.",
         "test": "Proof callout extension and headline vs control."},
    ]
    for o in (supplied_offers or []):
        angles.append({"angle": "Supplied offer", "hypothesis": f"Test offer: {o}",
                       "test": f"Promote '{o}' as primary offer in copy and sitelink/promotion assets."})
    if goal and goal.lower() in ("leads", "lead", "signups", "demo"):
        angles.insert(0, {"angle": "Lead magnet", "hypothesis": "A low-friction lead magnet beats a hard demo ask.",
                          "test": "Gated asset / instant value vs direct demo CTA."})
    return angles


# ---------------------------------------------------------------------------
# Assembly
# ---------------------------------------------------------------------------

def build_brief(inputs, findings):
    findings = findings or {}
    competitors = findings.get("competitors", [])
    return {
        "inputs": inputs,
        "competitors": competitors,
        "query_list": build_query_list(inputs["brand"], inputs["url"], inputs["vertical"],
                                        inputs["geo"], competitors),
        "personas": build_personas(findings.get("personas")),
        "demand_checklist": [{"item": k, "question": v} for k, v in DEMAND_CHECKLIST],
        "demand_notes": findings.get("demand_notes", "TODO -- summarize what the searches revealed."),
        "audience_hypotheses": build_audience_hypotheses(inputs["vertical"], findings.get("audience_signals")),
        "offer_hypotheses": build_offer_hypotheses(inputs["vertical"], inputs["goal"], findings.get("offers")),
    }


# ---------------------------------------------------------------------------
# Markdown rendering
# ---------------------------------------------------------------------------

def render_markdown(brief):
    i = brief["inputs"]
    L = []
    L.append(f"# Google Ads Research Brief: {i['brand'] or i['vertical']}")
    L.append("")
    L.append(f"- Brand: {i['brand'] or 'n/a'}  |  URL: {i['url'] or 'n/a'}")
    L.append(f"- Vertical: {i['vertical']}  |  Geo: {i['geo'] or 'n/a'}  |  Goal: {i['goal'] or 'n/a'}")
    if brief["competitors"]:
        L.append(f"- Known competitors: {', '.join(brief['competitors'])}")
    L.append("")

    L.append("## 1. Prioritized web-search query list")
    L.append("")
    L.append("| Priority | Query | Why it matters |")
    L.append("|---|---|---|")
    for q in brief["query_list"]:
        L.append(f"| {q['priority']} | `{q['query']}` | {q['why']} |")
    L.append("")

    L.append("## 2. ICP / persona skeleton")
    L.append("")
    L.append("| " + " | ".join(f.replace("_", " ").title() for f in PERSONA_FIELDS) + " |")
    L.append("|" + "---|" * len(PERSONA_FIELDS))
    for p in brief["personas"]:
        L.append("| " + " | ".join(str(p.get(f, "")) for f in PERSONA_FIELDS) + " |")
    L.append("")

    L.append("## 3. Demand / SERP-landscape checklist")
    L.append("")
    for c in brief["demand_checklist"]:
        L.append(f"- [ ] **{c['item']}** -- {c['question']}")
    L.append("")
    L.append(f"_Findings:_ {brief['demand_notes']}")
    L.append("")

    L.append("## 4. Audience-signal hypotheses (mapped to Google audience types)")
    L.append("")
    L.append("| Signal | Google audience type | How to use it |")
    L.append("|---|---|---|")
    for h in brief["audience_hypotheses"]:
        L.append(f"| {h['signal']} | {h['google_audience']} | {h['use']} |")
    L.append("")

    L.append("## 5. Offer / angle hypotheses to test")
    L.append("")
    L.append("| Angle | Hypothesis | How to test |")
    L.append("|---|---|---|")
    for o in brief["offer_hypotheses"]:
        L.append(f"| {o['angle']} | {o['hypothesis']} | {o['test']} |")
    L.append("")
    return "\n".join(L)


# ---------------------------------------------------------------------------
# Demo data
# ---------------------------------------------------------------------------

DEMO_INPUTS = {
    "brand": "FlowDesk",
    "url": "flowdesk.io",
    "vertical": "project management SaaS",
    "geo": "US",
    "goal": "leads",
}

DEMO_FINDINGS = {
    "competitors": ["Asana", "Monday", "ClickUp"],
    "personas": [
        {"name": "Ops Lead", "role": "Head of Operations", "trigger": "team outgrew spreadsheets",
         "primary_pain": "no single source of truth", "objection": "migration effort",
         "search_phrasing": "best project management software", "value_to_you": "high LTV, multi-seat"},
    ],
    "demand_notes": "Strong commercial intent on 'best ... software' and heavy 'X vs Y' comparison volume.",
    "audience_signals": ["Visited /pricing twice", "Engaged with onboarding webinar"],
    "offers": ["14-day free trial, no card", "Free white-glove migration"],
}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--brand", default="")
    p.add_argument("--url", default="")
    p.add_argument("--vertical", default="")
    p.add_argument("--geo", default="")
    p.add_argument("--goal", default="", help="leads | sales | traffic | awareness")
    p.add_argument("--findings", default=None, help="Path to findings JSON to fill the brief")
    p.add_argument("--demo", action="store_true", help="Run on built-in sample SaaS advertiser")
    p.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    return p.parse_args()


def main():
    args = parse_args()

    if args.demo:
        inputs, findings = dict(DEMO_INPUTS), DEMO_FINDINGS
    else:
        if not args.vertical:
            print("error: --vertical is required (or use --demo)", file=sys.stderr)
            sys.exit(2)
        inputs = {"brand": args.brand, "url": args.url, "vertical": args.vertical,
                  "geo": args.geo, "goal": args.goal}
        findings = None
        if args.findings:
            with open(args.findings) as f:
                findings = json.load(f)

    brief = build_brief(inputs, findings)

    if args.json:
        print(json.dumps(brief, indent=2))
    else:
        print(render_markdown(brief))


if __name__ == "__main__":
    main()

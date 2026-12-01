#!/usr/bin/env python3
"""
keyword_expander.py -- Expand seed terms into a structured Google Ads keyword plan.

Takes seed terms and produces, with stdlib only:
  - Modifier variants (buy, best, near me, pricing, software, free, top, ...)
  - Match-type formatting for each keyword (exact, phrase, broad)
  - Search-intent classification (transactional / commercial / informational /
    navigational)
  - Themed ad-group clustering via simple token-overlap similarity
  - Deduplication across the whole plan

Usage:
    python3 keyword_expander.py --demo
    python3 keyword_expander.py --demo --json
    python3 keyword_expander.py --seeds "crm software, project management tool"
    python3 keyword_expander.py --seeds "running shoes" --brand Nike --geo "near me"

Intent drives match type: transactional/commercial terms favor exact and
phrase (control), informational terms stay phrase/broad and often belong in a
separate campaign so they do not drain conversion budgets.
"""

import argparse
import json
import re
import sys


# ---------------------------------------------------------------------------
# Modifiers grouped by the intent they imply
# ---------------------------------------------------------------------------

MODIFIERS = {
    "transactional": ["buy", "order", "pricing", "price", "cost", "quote",
                      "discount", "deal", "free trial", "demo", "near me"],
    "commercial":    ["best", "top", "best of", "review", "reviews", "compare",
                      "comparison", "alternative", "vs", "software", "tool",
                      "platform", "service", "for small business"],
    "informational": ["how to", "what is", "guide", "examples", "tips",
                      "tutorial", "ideas", "benefits"],
}

# Where the modifier goes relative to the seed: prefix or suffix
PREFIX_MODS = {"buy", "order", "best", "top", "best of", "compare", "how to",
               "what is", "free trial", "cheap", "free"}


# ---------------------------------------------------------------------------
# Intent classification
# ---------------------------------------------------------------------------

INTENT_SIGNALS = {
    "transactional": ["buy", "order", "price", "pricing", "cost", "quote",
                      "discount", "deal", "coupon", "near me", "for sale",
                      "free trial", "demo", "sign up", "signup", "subscribe"],
    "commercial":    ["best", "top", "review", "compare", "comparison", "vs",
                      "alternative", "software", "tool", "platform", "service",
                      "solution", "for small business", "for enterprise"],
    "informational": ["how", "what", "why", "guide", "tutorial", "examples",
                      "tips", "ideas", "learn", "meaning", "definition",
                      "benefits", "vs traditional"],
}


def classify_intent(keyword, brand_tokens):
    kw = keyword.lower()
    tokens = set(re.findall(r"[a-z0-9']+", kw))
    # Navigational: contains a brand token
    if brand_tokens and tokens & brand_tokens:
        return "navigational"
    # Score each intent by signal hits; transactional wins ties (highest value)
    scores = {}
    for intent, signals in INTENT_SIGNALS.items():
        scores[intent] = sum(1 for s in signals if s in kw)
    best = max(scores, key=lambda k: (scores[k],
              {"transactional": 3, "commercial": 2, "informational": 1}[k]))
    if scores[best] == 0:
        # No signal -> treat a bare product/category term as commercial intent
        return "commercial"
    return best


# Match types recommended per intent
INTENT_MATCH_TYPES = {
    "transactional": ["exact", "phrase"],
    "commercial":    ["exact", "phrase"],
    "navigational":  ["exact", "phrase"],
    "informational": ["phrase", "broad"],
}


def format_match_types(keyword, intents):
    out = {}
    for mt in INTENT_MATCH_TYPES.get(intents, ["phrase", "broad"]):
        if mt == "exact":
            out[mt] = f"[{keyword}]"
        elif mt == "phrase":
            out[mt] = f'"{keyword}"'
        else:
            out[mt] = keyword
    return out


# ---------------------------------------------------------------------------
# Expansion
# ---------------------------------------------------------------------------

def expand_seed(seed, geo):
    seed = seed.strip().lower()
    variants = {seed}
    for mods in MODIFIERS.values():
        for m in mods:
            if m == "near me" and geo:
                m = geo.strip().lower()
            if m in PREFIX_MODS:
                variants.add(f"{m} {seed}")
            else:
                variants.add(f"{seed} {m}")
    return variants


# ---------------------------------------------------------------------------
# Token-overlap clustering into themed ad groups
# ---------------------------------------------------------------------------

STOPWORDS = {"the", "a", "an", "for", "to", "of", "and", "or", "best", "top",
             "buy", "near", "me", "how", "what", "is", "vs", "in", "on", "with"}


def core_tokens(keyword):
    toks = [t for t in re.findall(r"[a-z0-9']+", keyword.lower())
            if t not in STOPWORDS and len(t) > 1]
    return set(toks)


def cluster_keywords(keywords, threshold=0.34):
    """Greedy single-link clustering on Jaccard token overlap. Stdlib only."""
    clusters = []  # each: {"tokens": set, "members": [kw]}
    for kw in keywords:
        kt = core_tokens(kw["keyword"])
        placed = False
        for c in clusters:
            inter = kt & c["tokens"]
            union = kt | c["tokens"]
            jac = len(inter) / len(union) if union else 0
            # join if Jaccard passes OR they share a meaningful head token
            if jac >= threshold or (inter and len(inter) >= 1 and len(kt) <= 3):
                c["members"].append(kw)
                c["tokens"] |= kt
                placed = True
                break
        if not placed:
            clusters.append({"tokens": set(kt), "members": [kw]})

    # Name each cluster by its most common non-stopword token
    groups = []
    for c in clusters:
        freq = {}
        for m in c["members"]:
            for t in core_tokens(m["keyword"]):
                freq[t] = freq.get(t, 0) + 1
        name = max(freq, key=freq.get) if freq else "general"
        groups.append({
            "ad_group": name.title(),
            "size": len(c["members"]),
            "keywords": sorted(c["members"], key=lambda k: k["keyword"]),
        })
    return sorted(groups, key=lambda g: -g["size"])


# ---------------------------------------------------------------------------
# Build the plan
# ---------------------------------------------------------------------------

def build_plan(seeds, brand, geo):
    brand_tokens = set(re.findall(r"[a-z0-9']+", (brand or "").lower()))
    seen = set()
    keywords = []
    for seed in seeds:
        for v in expand_seed(seed, geo):
            if v in seen:
                continue
            seen.add(v)
            intent = classify_intent(v, brand_tokens)
            keywords.append({
                "keyword": v,
                "seed": seed.strip().lower(),
                "intent": intent,
                "match_types": format_match_types(v, intent),
            })
    groups = cluster_keywords(keywords)
    intent_counts = {}
    for k in keywords:
        intent_counts[k["intent"]] = intent_counts.get(k["intent"], 0) + 1
    return {
        "seeds": [s.strip().lower() for s in seeds],
        "total_keywords": len(keywords),
        "intent_counts": intent_counts,
        "ad_groups": groups,
    }


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def render_markdown(plan):
    L = []
    L.append("# Keyword Plan")
    L.append("")
    L.append(f"Seeds: {', '.join(plan['seeds'])}  |  Total keywords: {plan['total_keywords']}")
    ic = ", ".join(f"{k}: {v}" for k, v in sorted(plan["intent_counts"].items()))
    L.append(f"Intent mix: {ic}")
    L.append("")
    for g in plan["ad_groups"]:
        L.append(f"## Ad group: {g['ad_group']} ({g['size']} keywords)")
        L.append("")
        L.append("| Keyword | Intent | Exact | Phrase | Broad |")
        L.append("|---|---|---|---|---|")
        for k in g["keywords"]:
            mt = k["match_types"]
            L.append(f"| {k['keyword']} | {k['intent']} | {mt.get('exact','')} "
                     f"| {mt.get('phrase','')} | {mt.get('broad','')} |")
        L.append("")
    return "\n".join(L)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

DEMO_SEEDS = ["crm software", "project management tool", "help desk"]


def parse_args():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--seeds", default="", help='Comma-separated seed terms, e.g. "crm,project tool"')
    p.add_argument("--brand", default="", help="Your brand name (marks brand terms as navigational)")
    p.add_argument("--geo", default="", help='Geo modifier to use instead of "near me", e.g. "London"')
    p.add_argument("--demo", action="store_true", help="Run on built-in sample seeds")
    p.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    return p.parse_args()


def main():
    args = parse_args()
    if args.demo:
        seeds = DEMO_SEEDS
    else:
        if not args.seeds.strip():
            print("error: provide --seeds or use --demo", file=sys.stderr)
            sys.exit(2)
        seeds = [s for s in args.seeds.split(",") if s.strip()]
    plan = build_plan(seeds, args.brand, args.geo)
    if args.json:
        print(json.dumps(plan, indent=2))
    else:
        print(render_markdown(plan))


if __name__ == "__main__":
    main()

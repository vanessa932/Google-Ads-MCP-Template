# Search Intent and Ad-Group Grouping

Two decisions shape a keyword plan: what each keyword's intent is, and how
keywords cluster into tightly themed ad groups. Get these right and Quality
Score, CTR, and conversion rate follow.

## Intent classification

Classify every keyword into one of four buckets. Intent decides match type,
bid, ad copy, and which campaign it belongs in.

### Transactional
The searcher wants to act now: buy, order, pricing, quote, free trial, demo,
near me. Highest value. Send to conversion-optimized ad groups and landing
pages, exact/phrase match, highest bids.

### Commercial
The searcher is comparing before deciding: best, top, review, vs, alternative,
software, tool, for small business. High value but not yet committed. Copy
should differentiate; landing pages should reduce evaluation friction.

### Informational
The searcher wants to learn: how to, what is, guide, examples, tips. Low
immediate purchase intent. Long payback. Keep in a separate campaign with its
own budget, lower bids, and a nurture-oriented destination (or exclude entirely
from a lean conversion account).

### Navigational
The searcher is looking for a specific brand. If it is your brand, defend it
cheaply and precisely. If it is a competitor's brand, that is conquesting --
handle it in the competitor-intel workflow, with trademark caution.

The `keyword_expander.py` script assigns intent from signal words and marks
brand terms (via `--brand`) as navigational.

## Why ad-group themes matter

Google rewards relevance. When every keyword in an ad group is tightly related,
you can write ads and choose a landing page that match all of them, which lifts
ad relevance, Quality Score, and CTR, and lowers CPC. A loose ad group forces
generic ads that match nothing well.

## Grouping method

Group by shared core meaning, not surface words. The script clusters by
token-overlap (Jaccard similarity on non-stopword tokens) and names each group
by its most frequent core token. Practically:

- One theme per ad group (for example "crm pricing" terms separate from "crm
  integrations" terms).
- Each group should support a single ad message and one landing page.
- Aim for a handful of keywords per group, not dozens of loosely related ones.
- Split when an ad group's keywords would need different ad copy to feel relevant.

### SKAG vs theme-tight groups
Single-keyword ad groups (SKAGs) maximize control but proliferate and fight
modern close-variant matching. The current best practice is theme-tight ad
groups: small, intent-consistent clusters that share copy and a landing page.
The clustering output is a starting point; refine by hand where intent or
landing-page fit differs.

## From plan to build

The output of `keyword_expander.py` is the skeleton: themed ad groups, each
keyword with its intent and formatted match types. Trim irrelevant variants,
split any group whose members need different copy, attach a landing page per
group, then layer negatives so groups do not steal each other's traffic.

# Google Ads Match Types

Match type controls how closely a user's search must relate to your keyword
before your ad is eligible. It is the single biggest lever on the
reach-vs-control tradeoff and on wasted spend.

## The three match types

### Exact -- `[keyword]`
Matches the keyword and close variants (same meaning, reordering, function
words, implied intent). Tightest control, lowest waste, lowest volume.
- Use for: proven, high-value, high-intent terms where you want maximum control
  and the best Quality Score.
- Bid: highest, because relevance and conversion rate are highest.

### Phrase -- `"keyword"`
Matches searches that include the meaning of the keyword. Broader than exact,
still constrained to your intent. The pragmatic default for most commercial terms.
- Use for: capturing intent variations without opening the floodgates.
- Bid: moderate.

### Broad -- `keyword`
Matches anything Google considers related, using the full context of the query,
user signals, and landing page. Highest reach, highest waste risk.
- Use ONLY with Smart Bidding (tCPA/tROAS) and a solid negative-keyword list and
  conversion data. Broad without smart bidding and negatives bleeds budget.
- Bid: let the smart bidding strategy set it; broad is a volume and discovery
  play, not a precision play.

## Match type by intent

Intent should drive match type (the `keyword_expander.py` script applies this):

| Intent | Recommended match types | Why |
|---|---|---|
| Transactional | exact, phrase | High value; protect with tight control. |
| Commercial | exact, phrase | Buyers comparing; control CTR and Quality Score. |
| Navigational (brand) | exact, phrase | Defend brand cheaply and precisely. |
| Informational | phrase, broad | Lower intent; discovery, often a separate campaign. |

Keep informational keywords out of the same campaign as conversion terms, or
they will consume budget that should buy clicks from ready buyers.

## Structure pattern

A durable structure is to run tightly themed ad groups with exact and phrase
match for control, plus a separate broad-match-with-smart-bidding campaign for
discovery. Mine the search-terms report from the broad campaign for new exact
keywords and for negatives (see `negative-keywords.md`).

## RLSA: match type meets audience

Remarketing Lists for Search Ads let you change bids or even loosen match type
for past visitors who search your terms. Because their intent is proven, you can
afford broader match and higher bids on an audience that already knows you. Pair
broad match with an RLSA bid-up to capture more of a warm audience safely.

## Common mistakes

- Running broad match with manual CPC and no negatives.
- One giant ad group mixing intents and match types (kills Quality Score and
  ad relevance).
- Never harvesting the search-terms report, so good queries never graduate to
  exact and waste never gets blocked.

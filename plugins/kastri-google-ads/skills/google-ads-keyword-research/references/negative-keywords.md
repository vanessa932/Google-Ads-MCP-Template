# Negative Keywords

Negatives are how you stop paying for clicks that will not convert. On broad and
phrase match especially, a disciplined negative list is the difference between a
profitable account and a leaky one.

## What a negative does

A negative keyword prevents your ad from showing on searches containing that
term. Like positive keywords, negatives have match types, but the semantics are
slightly different and the defaults are more literal.

## Negative match types

- Negative broad: blocks searches containing all the words (in any order), but
  not close variants or synonyms. The workhorse for blocking themes.
- Negative phrase: blocks searches containing the words in order.
- Negative exact: blocks only the exact query (and very close variants).

Note: negatives do NOT match close variants the way positive keywords do, so add
plural and common misspellings of important negatives explicitly.

## List levels: where to apply a negative

- Ad group level: block a term in one ad group, often to stop two ad groups from
  competing for the same query. Narrowest.
- Campaign level: block a term across a whole campaign.
- Account / shared negative list: block a term everywhere. Use for universal
  junk: "jobs", "salary", "free", "crack", "torrent", competitor irrelevance,
  adult terms, and brand-safety exclusions.

Rule of thumb: the more widespread the waste, the higher the list level. The
`negative_keyword_miner.py` script promotes an n-gram to account level when it
wastes spend across four or more terms, campaign level otherwise.

## Mining the search-terms report

The search-terms report shows the actual queries that triggered your ads. This
is the source of truth for both new keywords and negatives.

The miner does two passes:
1. Term-level: any search term with real cost and zero conversions over your
   threshold becomes a negative-exact candidate (block that precise query).
2. N-gram-level: words and 2-3 word phrases that recur across many
   zero-conversion terms become higher-leverage negatives. One n-gram negative
   blocks every future query containing it, so it is worth more than blocking
   terms one at a time. The miner only recommends an n-gram if it never appears
   in any converting term, so you do not block good traffic.

## Thresholds and judgment

- Set `--min-cost` to roughly your target CPA's fraction (do not wait for a full
  CPA of waste on a single term before acting on a clear junk pattern).
- Give terms enough clicks/cost to be statistically meaningful before calling
  them dead; one expensive click is not proof.
- Always sanity-check n-gram recommendations against intent. "free" is usually
  junk for a paid product, but not if you sell a freemium product where "free"
  searchers convert to trials.

## Cadence

Review the search-terms report weekly for active campaigns, monthly for stable
ones. After adding broad-match keywords or launching a new campaign, review more
frequently while the system learns. Maintain a shared account-level negative
list for universal junk so every campaign inherits it.

# Reading Auction Insights

The Auction Insights report shows how you compare to other advertisers competing
in the same auctions. It is the primary feedback loop for conquesting and for
deciding where to push, hold, or pull back. Read each metric as a signal that
implies a specific action.

## The metrics and what each implies

### Impression Share (IS)
The share of impressions you received out of those you were eligible for.
- Low IS on terms you want to win: you are leaving demand on the table. Check
  whether the cause is rank (Quality Score x bid) or budget.
- Action: if budget-limited, raise budget or tighten targeting; if rank-limited,
  improve ad relevance, landing page, and expected CTR, or raise bids.

### Lost IS (rank) and Lost IS (budget)
Why you missed eligible impressions.
- Lost IS (budget): your daily budget ran out. The auction wants to give you
  more volume than you are paying for. Action: raise budget on profitable
  campaigns before doing anything else.
- Lost IS (rank): your Ad Rank was too low. Action: improve Quality Score
  (relevance, expected CTR, landing-page experience) and/or bids. Throwing bid
  at a rank problem without fixing relevance is expensive.

### Overlap Rate
How often another advertiser's ad showed at the same time as yours.
- A high overlap rate with a specific competitor means you are consistently in
  the same auctions; they are a direct rival for this demand.
- Action: prioritize that competitor for conquesting and for a strong USP; they
  are who you actually beat or lose to.

### Position Above Rate
How often a competitor's ad showed above yours when both appeared.
- High position-above-rate against you means that competitor consistently
  outranks you. They are winning the click before users reach your ad.
- Action: if they are a high-value auction, close the Ad Rank gap (relevance,
  bids, extensions/assets). If you trail them on the gap matrix too, consider
  not competing head-to-head on their terms.

### Top of Page Rate and Abs. Top of Page Rate
How often your ad showed at the top, and at the absolute top, of the page.
- Low top-of-page rate on high-intent terms costs CTR and conversions.
- Action: improve Ad Rank or use a target-impression-share or top-of-page bid
  approach for the terms that must be seen first.

### Outranking Share
How often your ad ranked higher than a given competitor, or showed when theirs
did not.
- Rising outranking share against a target competitor means conquesting and rank
  work is paying off.
- Action: a good KPI to track over time per conquested competitor.

## Turning insights into conquesting decisions

1. Find your highest overlap-rate competitors -- these are the real rivals worth
   a battlecard and conquest campaign.
2. Cross-reference with the win/loss from `competitor_gap_matrix.py`. High
   overlap plus you-win = attack hard. High overlap plus you-trail = fix Ad Rank
   or avoid head-to-head.
3. Watch position-above-rate and outranking share over time to confirm
   conquesting is moving the needle, not just spending.
4. Always separate budget-limited from rank-limited losses before changing bids;
   the fix is different and bidding into a budget cap wastes money.

## Cadence and caveats

Review Auction Insights monthly, and after any major bid, budget, or competitor
change. The report is directional, not absolute: it is sampled and segmented, so
treat trends and large gaps as signal and small fluctuations as noise.

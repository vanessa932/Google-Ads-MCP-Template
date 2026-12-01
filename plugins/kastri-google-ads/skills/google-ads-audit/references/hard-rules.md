# Hard Rules: Combinations That Must Never Co-Occur

These are quality gates. The scorer does not enforce them directly, but the
audit workflow must flag any of these combinations as a critical failure,
because each one quietly wastes budget or corrupts the bidding signal regardless
of how good the rest of the account looks.

## The non-negotiable combinations

| Combination | Why it is broken | The fix |
|---|---|---|
| **Broad match + Manual CPC** | Broad match casts a wide net; without Smart Bidding to control which queries are worth paying for, it burns budget on irrelevant terms. | Pair broad match only with Smart Bidding (tCPA/tROAS), or move to phrase/exact under manual control. |
| **Pageview as a primary conversion** | Inflates conversion counts and trains Smart Bidding to buy traffic instead of customers. | Demote the pageview action to secondary (observation) or delete it; make a real outcome primary. |
| **tCPA set far below feasible CPC on a tiny budget** | The campaign can never gather enough conversions to exit the learning phase; it under-delivers and starves. | Raise the tCPA to a realistic level, or raise the budget; rule of thumb, budget should clear roughly 30 conversions in the conversion window. |
| **GA4 import AND a Google Ads tag for the same event** | Double-counts conversions, inflating ROAS and misguiding bidding. | Pick one source of truth per event. |
| **Auto-tagging off while importing conversions / running Enhanced Conversions** | No gclid means imports and Enhanced Conversions cannot match clicks to conversions. | Turn auto-tagging on. |
| **Smart Bidding with no conversion tracking** | The strategy has no signal to optimize toward; it bids blind. | Install and verify conversion tracking before enabling tCPA/tROAS. |
| **Targeting EEA/UK with no Consent Mode v2** | Declined visitors produce zero data and Google may stop accepting ad signals. | Implement Advanced Consent Mode v2 via the CMP and GTM. |

## How to apply them

1. After running `account_health_scorer.py`, scan the account for each
   combination above.
2. Any hit is a critical finding, full stop - it goes to the top of the fix
   list ahead of the weighted score's own ordering.
3. State the combination plainly, the budget or signal it is destroying, and the
   single corrective action. Do not soften it; these are the issues that make an
   otherwise B-grade account perform like an F.

## Why hard rules sit outside the score

The weighted score answers "how healthy is the account on average?" Hard rules
answer "is there a single landmine that invalidates the average?" An account can
score 80 and still be hemorrhaging budget because of one broad-match-plus-manual
campaign. Always check both.

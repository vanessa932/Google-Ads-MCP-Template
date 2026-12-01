# Google Ads RSA and Performance Max Specs

Exact character limits and asset counts for Google Ads text formats. Stay inside
these or the ad is rejected on import. `scripts/rsa_validator.py` enforces them.

---

## Responsive Search Ads (RSA)

| Element | Limit | Count | Notes |
|---------|-------|-------|-------|
| Headline | 30 chars | up to 15 (min 3) | Provide all 15 for best Ad Strength; Google mixes them |
| Description | 90 chars | up to 4 (min 2) | Google shows up to 2 at a time |
| Display URL path | 15 chars each | 2 path fields | Auto-appended to the domain |
| Final URL | no char limit | 1 | Must resolve and match the display domain |

Counts include spaces. Emoji and special characters are disallowed in text ads.

## Performance Max asset group (text)

| Element | Limit | Count |
|---------|-------|-------|
| Headline | 30 chars | up to 5 (min 3) |
| Long headline | 90 chars | up to 5 (min 1) |
| Description | 90 chars | up to 5 (min 2) |
| Short description | 60 chars | 1 |
| Business name | 25 chars | 1 |

PMax asset groups also take images, logos, and video, but those are out of scope
for copy validation. Provide the maximum number of text assets; PMax, like RSA,
rewards more assets with more combinations to test.

## Responsive Display Ads (for reference)

| Element | Limit | Count |
|---------|-------|-------|
| Short headline | 30 chars | up to 5 |
| Long headline | 90 chars | 1 |
| Description | 90 chars | up to 5 |
| Business name | 25 chars | 1 |

---

## Pinning

You can pin a headline to position 1, 2, or 3 (or a description to 1 or 2). A
pinned asset only ever shows in that position.

- Pin only when truly required: a brand name that must lead, or a compliance
  disclaimer that must appear.
- Every pin reduces the combinations Google can test, which lowers Ad Strength.
  If you pin two assets to position 1, Google rotates only those two there.
- Default to zero pins. The `ad_strength_estimator.py` applies a penalty for
  over-pinning (more than 3 headlines or 2 descriptions pinned).

---

## Ad Strength

Google rates each RSA Poor / Average / Good / Excellent. It is not a Quality
Score input directly, but stronger ads tend to win more auctions. Google rewards:

- Using all 15 headline slots and all 4 descriptions.
- Headline uniqueness (no repeats, no two headlines saying the same thing).
- Including the ad group's keyword in several headlines.
- Variety in headline length and angle.
- Minimal pinning.

`scripts/ad_strength_estimator.py` predicts the rating from these signals and
returns the specific gaps to close. It is a proxy for Google's undisclosed exact
score, used to catch Poor/Average ads before launch.

---

## Quick pre-flight before generating the Editor CSV

1. Run `rsa_validator.py` -> fix all over-limit and policy issues (score >= 70).
2. Run `ad_strength_estimator.py` -> reach Good or Excellent.
3. Only then build the import file with the campaign-setup CSV generator.

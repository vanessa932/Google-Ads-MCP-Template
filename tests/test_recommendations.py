"""Recommendation writes: budget increases are never applied."""

import pytest
from fastmcp.exceptions import ToolError

from ads_mcp.tools import optimization, recommendations

FAKE_CID = "1234567890"
BUDGET = "customers/1234567890/recommendations/b1"
BROAD = "customers/1234567890/recommendations/k1"
ASSET = "customers/1234567890/recommendations/a1"


@pytest.fixture
def open_recs(monkeypatch):
    recs = [
        {
            "recommendation.resource_name": BUDGET,
            "recommendation.type": "CAMPAIGN_BUDGET",
        },
        {
            "recommendation.resource_name": BROAD,
            "recommendation.type": "USE_BROAD_MATCH_KEYWORD",
        },
        {
            "recommendation.resource_name": ASSET,
            "recommendation.type": "CALLOUT_ASSET",
        },
    ]
    monkeypatch.setattr(
        recommendations, "list_open_recommendations", lambda cid: recs
    )

    def no_api(*a, **k):
        raise AssertionError("API must not be called")

    monkeypatch.setattr(recommendations, "_call", no_api)
    return recs


def test_classify():
    assert optimization.classify("CAMPAIGN_BUDGET") == "dismiss_only"
    assert optimization.classify("MOVE_UNUSED_BUDGET") == "dismiss_only"
    assert optimization.classify("USE_BROAD_MATCH_KEYWORD") == "review"
    assert optimization.classify("CALLOUT_ASSET") == "apply"


def test_budget_increase_never_applied(open_recs):
    with pytest.raises(ToolError, match="increase budget"):
        recommendations.apply_recommendations(
            FAKE_CID, [BUDGET], confirm_risky=True
        )


def test_apply_all_refuses_budget(open_recs):
    with pytest.raises(ToolError, match="increase budget"):
        recommendations.apply_recommendations(FAKE_CID, '["ALL"]')


def test_risky_needs_confirmation(open_recs):
    with pytest.raises(ToolError, match="confirm_risky"):
        recommendations.apply_recommendations(FAKE_CID, [BROAD])


def test_preview_does_not_call_api(open_recs):
    out = recommendations.apply_recommendations(
        FAKE_CID, [ASSET], validate_only=True
    )
    assert out["validate_only"] is True
    out = recommendations.dismiss_recommendations(
        FAKE_CID, ["ALL"], validate_only=True
    )
    assert len(out["would_dismiss"]) == 3


def test_unknown_recommendation(open_recs):
    with pytest.raises(ToolError, match="Not open"):
        recommendations.dismiss_recommendations(
            FAKE_CID, ["customers/1234567890/recommendations/zz"]
        )

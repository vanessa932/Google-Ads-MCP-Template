"""Conversion writes must send an explicit update_mask, so False sticks."""

from unittest import mock

from google.ads.googleads.client import GoogleAdsClient
from google.oauth2.credentials import Credentials

from ads_mcp.tools import conversions

FAKE_CID = "1234567890"


def _client():
    return GoogleAdsClient(
        credentials=Credentials(token="fake"),
        developer_token=None,
        use_proto_plus=True,
    )


def _capture(monkeypatch, rows):
    sent = []
    monkeypatch.setattr(conversions.utils, "get_googleads_client", _client)
    monkeypatch.setattr(
        conversions.utils,
        "mutate",
        lambda svc, req, meth, cid, ops, vo: sent.append(ops)
        or {"validate_only": vo, "resource_names": []},
    )
    monkeypatch.setattr(
        conversions.utils, "run_query", mock.Mock(side_effect=rows)
    )
    return sent


def test_secondary_sends_mask_and_reports_persisted(monkeypatch):
    sent = _capture(
        monkeypatch,
        [
            [
                {
                    "conversion_action.primary_for_goal": False,
                    "conversion_action.category": "PAGE_VIEW",
                    "conversion_action.origin": "WEBSITE",
                }
            ],
            [],
        ],
    )
    out = conversions.set_conversion_action_primary(FAKE_CID, "42", False)
    assert list(sent[0][0].update_mask.paths) == ["primary_for_goal"]
    assert sent[0][0].update.primary_for_goal is False
    assert out["persisted"] is True


def test_not_persisted_is_flagged(monkeypatch):
    _capture(
        monkeypatch,
        [
            [
                {
                    "conversion_action.primary_for_goal": True,
                    "conversion_action.category": "GET_DIRECTIONS",
                    "conversion_action.origin": "GOOGLE_HOSTED",
                }
            ],
            [],
        ],
    )
    out = conversions.set_conversion_action_primary(FAKE_CID, "42", "false")
    assert out["persisted"] is False
    assert "warning" in out


def test_campaign_goals_false_has_mask(monkeypatch):
    sent = _capture(monkeypatch, [])
    conversions.set_campaign_conversion_goals(
        FAKE_CID,
        "7",
        '[{"category": "PAGE_VIEW", "origin": "WEBSITE", "biddable": false}]',
        validate_only=True,
    )
    assert list(sent[0][0].update_mask.paths) == ["goal_config_level"]
    assert list(sent[1][0].update_mask.paths) == ["biddable"]
    assert sent[1][0].update.biddable is False


def test_customer_goals_false_has_mask(monkeypatch):
    sent = _capture(monkeypatch, [])
    conversions.set_customer_conversion_goals(
        FAKE_CID,
        [{"category": "PAGE_VIEW", "origin": "WEBSITE", "biddable": False}],
        validate_only=True,
    )
    assert sent[0][0].update.resource_name.endswith("PAGE_VIEW~WEBSITE")
    assert list(sent[0][0].update_mask.paths) == ["biddable"]

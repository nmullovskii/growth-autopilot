import pytest
from app.policies.engine import PolicyEngine
from app.policies.reddit_policy import REDDIT_POLICY
from app.policies.meta_policy import META_POLICY


def test_reddit_policy_allows_valid_post():
    ok, violations = PolicyEngine().validate_action(
        ["reddit_policy"], "create_post",
        {"subreddit": "edtech", "title": "Feedback wanted on our app", "body": "We built something cool."},
    )
    assert ok
    assert violations == []


def test_reddit_policy_blocks_forbidden_phrase():
    ok, violations = PolicyEngine().validate_action(
        ["reddit_policy"], "create_post",
        {"title": "buy now and get 50% off", "body": "limited time"},
    )
    assert not ok
    assert any("buy now" in v for v in violations)


def test_reddit_policy_blocks_disallowed_action():
    ok, violations = PolicyEngine().validate_action(
        ["reddit_policy"], "send_dm",
        {"user": "testuser", "message": "hello"},
    )
    assert not ok


def test_meta_policy_blocks_guaranteed():
    ok, violations = PolicyEngine().validate_action(
        ["meta_ads_policy"], "create_campaign",
        {"name": "Test Campaign", "body": "guaranteed results"},
    )
    assert not ok
    assert any("guaranteed" in v for v in violations)


def test_meta_policy_allows_clean_campaign():
    ok, violations = PolicyEngine().validate_action(
        ["meta_ads_policy"], "create_campaign",
        {"name": "EU Launch Campaign", "objective": "APP_INSTALLS"},
    )
    assert ok


def test_policy_bundle_get_violations():
    violations = REDDIT_POLICY.get_violations("create_post", {"title": "DM me for more info"})
    assert len(violations) > 0


def test_unknown_policy_id_ignored():
    ok, violations = PolicyEngine().validate_action(
        ["nonexistent_policy"], "create_post", {"title": "hello"},
    )
    assert ok
    assert violations == []

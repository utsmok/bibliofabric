"""Unit tests for RateLimitInfo and RateLimitStatus helper methods."""

import pytest

from bibliofabric.openalex import PerSecondLimits, RateLimitInfo, RateLimitStatus

from ..conftest import load_fixture


def test_helpers_on_rate_limit_fixture():
    status = RateLimitStatus.model_validate(load_fixture("rate_limit.json"))
    info = status.rate_limit
    assert isinstance(info, RateLimitInfo)
    assert isinstance(info.per_second_limits, PerSecondLimits)

    assert info.total_remaining_usd == pytest.approx(0.9929)
    assert status.total_remaining_usd == pytest.approx(0.9929)
    assert info.total_credits_remaining == 9929
    assert status.total_credits_remaining == 9929

    assert info.remaining_calls() == 9929
    assert status.remaining_calls("search") == 992
    assert status.remaining_calls("search_rerank") == 496
    assert status.remaining_calls("content") == 99
    assert status.remaining_calls("singleton") is None
    assert status.remaining_calls("unknown") is None

    assert info.can_afford(9929) is True
    assert info.can_afford(9930) is False
    assert status.can_afford(992, "search") is True
    assert status.can_afford(993, "search") is False
    assert status.can_afford(1, "singleton") is None
    assert status.can_afford(1, "unknown") is None

    summary = status.summary()
    assert summary == info.summary()
    assert "$0.9929 USD remaining" in summary
    assert "9,929 credits remaining" in summary
    assert "27558s" in summary
    assert "30 req/s" in summary


def test_helpers_sum_prepaid_and_onetime_balances():
    info = RateLimitInfo(
        daily_remaining_usd=0.1,
        prepaid_remaining_usd=0.2,
        credits_remaining=100,
        onetime_credits_remaining=250,
        credit_costs={"list": 1, "search": 10},
    )
    assert info.total_remaining_usd == 0.3
    assert info.total_credits_remaining == 350
    assert info.remaining_calls("list") == 350
    assert info.remaining_calls("search") == 35


def test_remaining_calls_uses_decimal_usd_fallback():
    info = RateLimitInfo(
        daily_remaining_usd=0.0003,
        endpoint_costs_usd={"list": 0.0001, "singleton": 0.0},
    )
    assert info.remaining_calls("list") == 3
    assert info.remaining_calls("singleton") is None
    assert info.can_afford(3, "list") is True
    assert info.can_afford(4, "list") is False


def test_helpers_handle_missing_rate_limit():
    status = RateLimitStatus()
    assert status.total_remaining_usd is None
    assert status.total_credits_remaining is None
    assert status.remaining_calls() is None
    assert status.can_afford(1) is None
    assert status.summary() == "no rate-limit data"

    empty = RateLimitInfo()
    assert empty.total_remaining_usd is None
    assert empty.total_credits_remaining is None
    assert empty.remaining_calls() is None
    assert empty.can_afford(1) is None
    assert empty.summary() == "no rate-limit data"


def test_can_afford_rejects_negative_calls():
    info = RateLimitInfo(credits_remaining=10, credit_costs={"list": 1})
    with pytest.raises(ValueError, match="non-negative"):
        info.can_afford(-1)

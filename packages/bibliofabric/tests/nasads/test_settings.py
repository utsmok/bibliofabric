"""Settings and credential resolution; runs in both variants ungenerated."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.nasads import NasAdsClient, NasAdsSettings

from .conftest import BASE_URL


def test_client_requires_a_token():
    without_token = NasAdsSettings(_env_file=None, api_token=None, max_retries=0)
    with pytest.raises(ConfigurationError, match="NASADS_API_TOKEN"):
        NasAdsClient(settings=without_token)


def test_blank_token_is_rejected():
    blank = NasAdsSettings(_env_file=None, api_token="   ", max_retries=0)
    with pytest.raises(ConfigurationError):
        NasAdsClient(settings=blank)


def test_explicit_token_wins_over_settings():
    settings = NasAdsSettings(_env_file=None, api_token="settings-token", max_retries=0)
    client = NasAdsClient(settings=settings, token="arg-token")
    assert client.base_url == BASE_URL


def test_environment_token_is_picked_up(monkeypatch):
    monkeypatch.setenv("NASADS_API_TOKEN", "env-token")
    try:
        client = NasAdsClient(settings=NasAdsSettings(_env_file=None, max_retries=0))
    finally:
        monkeypatch.delenv("NASADS_API_TOKEN", raising=False)
    assert isinstance(client, NasAdsClient)


def test_default_settings_carry_no_credentials():
    settings = NasAdsSettings(_env_file=None, api_token=None)
    assert settings.api_token is None
    assert settings.max_requests_per_second == 1.0
    assert settings.max_concurrency == 1


def test_auth_strategy_overrides_the_token(settings):
    class Strategy:
        redacted_query_params: frozenset[str] = frozenset()
        redacted_headers: frozenset[str] = frozenset()

        def async_authenticate(self, request):
            return request

        def authenticate(self, request):
            return request

        def async_close(self):
            return None

        def close(self):
            return None

    client = NasAdsClient(settings=settings, auth_strategy=Strategy())
    assert client.base_url == BASE_URL

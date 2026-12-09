"""Package surface and the settings the client derives from the source."""

from bibliofabric import jct
from bibliofabric.jct import JctClient, JctSettings


def test_every_exported_name_is_importable():
    missing = [name for name in jct.__all__ if not hasattr(jct, name)]
    assert missing == [], f"__all__ names without a binding: {missing}"


def test_settings_default_to_the_harvest_pace_and_redirects():
    settings = JctSettings(_env_file=None)
    assert settings.max_requests_per_second == 1.0
    assert settings.max_concurrency == 2
    assert settings.follow_redirects is True
    assert settings.max_retries == 3


def test_settings_read_the_jct_env_prefix(monkeypatch):
    monkeypatch.setenv("JCT_MAILTO", "harvest@example.org")
    monkeypatch.setenv("JCT_MAX_CONCURRENCY", "4")
    settings = JctSettings(_env_file=None)
    assert settings.mailto == "harvest@example.org"
    assert settings.max_concurrency == 4


def test_the_client_sends_csv_accept_and_homes_on_the_api_host():
    settings = JctSettings(_env_file=None)
    client = JctClient(settings=settings)
    assert client._default_headers == {"Accept": "text/csv, */*"}
    assert client.base_url == "https://api.journalcheckertool.org"


def test_the_base_url_override_is_for_testing():
    settings = JctSettings(_env_file=None)
    client = JctClient(settings=settings, base_url="http://jct.test")
    assert client.base_url == "http://jct.test"

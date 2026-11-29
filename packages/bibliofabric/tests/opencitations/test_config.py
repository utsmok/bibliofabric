"""Settings: defaults, environment prefix, cached loader."""

import pytest

from bibliofabric.opencitations import OpenCitationsSettings, get_settings

#: Every variable of the ``OPENCITATIONS_`` prefix; the suite must not depend on
#: any of them being set or unset in the developer's shell.
PREFIX_VARS = [
    "OPENCITATIONS_MAX_REQUESTS_PER_SECOND",
    "OPENCITATIONS_MAX_CONCURRENCY",
    "OPENCITATIONS_TIMEOUT",
    "OPENCITATIONS_CONNECT_TIMEOUT",
    "OPENCITATIONS_FOLLOW_REDIRECTS",
    "OPENCITATIONS_MAX_RETRIES",
    "OPENCITATIONS_MAX_RETRY_WAIT",
    "OPENCITATIONS_RATE_LIMITS",
    "OPENCITATIONS_USER_AGENT",
    "OPENCITATIONS_MAILTO",
]


@pytest.fixture(autouse=True)
def _clear_prefix(monkeypatch):
    for name in PREFIX_VARS:
        monkeypatch.delenv(name, raising=False)


def test_defaults(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    settings = OpenCitationsSettings()
    assert settings.max_requests_per_second == 3.0
    assert settings.max_concurrency == 3
    assert settings.max_retries == 3


def test_environment_prefix(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("OPENCITATIONS_MAX_REQUESTS_PER_SECOND", "1.5")
    monkeypatch.setenv("OPENCITATIONS_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("OPENCITATIONS_TIMEOUT", "12")
    settings = OpenCitationsSettings()
    assert settings.max_requests_per_second == 1.5
    assert settings.max_concurrency == 1
    assert settings.timeout == 12.0


def test_unrelated_prefix_is_ignored(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("OPENCITATIONSX_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("OPENALEX_MAX_CONCURRENCY", "1")
    assert OpenCitationsSettings().max_concurrency == 3


def test_get_settings_is_cached(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("OPENCITATIONS_MAX_CONCURRENCY", "2")
    get_settings.cache_clear()
    assert get_settings().max_concurrency == 2
    monkeypatch.setenv("OPENCITATIONS_MAX_CONCURRENCY", "3")
    assert get_settings().max_concurrency == 2
    get_settings.cache_clear()


def test_user_agent_names_the_package(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert (
        OpenCitationsSettings()
        .effective_user_agent()
        .startswith("bibliofabric.opencitations/")
    )

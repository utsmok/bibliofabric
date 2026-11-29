"""Settings: defaults, environment prefix, cached loader."""

import pytest

from bibliofabric.doi import DoiSettings, get_settings

#: Every variable of the ``DOI_`` prefix; the suite must not depend on
#: any of them being set or unset in the developer's shell.
PREFIX_VARS = [
    "DOI_MAX_REQUESTS_PER_SECOND",
    "DOI_MAX_CONCURRENCY",
    "DOI_TIMEOUT",
    "DOI_CONNECT_TIMEOUT",
    "DOI_FOLLOW_REDIRECTS",
    "DOI_MAX_RETRIES",
    "DOI_MAX_RETRY_WAIT",
    "DOI_RATE_LIMITS",
    "DOI_USER_AGENT",
    "DOI_MAILTO",
]


@pytest.fixture(autouse=True)
def _clear_prefix(monkeypatch):
    for name in PREFIX_VARS:
        monkeypatch.delenv(name, raising=False)


def test_defaults(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    settings = DoiSettings()
    assert settings.max_requests_per_second == 2.0
    assert settings.max_concurrency == 2
    assert settings.timeout == 60.0
    assert settings.max_retries == 3
    assert settings.follow_redirects is False


def test_environment_prefix(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DOI_MAX_REQUESTS_PER_SECOND", "1")
    monkeypatch.setenv("DOI_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("DOI_TIMEOUT", "90")
    monkeypatch.setenv("DOI_FOLLOW_REDIRECTS", "true")
    settings = DoiSettings()
    assert settings.max_requests_per_second == 1.0
    assert settings.max_concurrency == 1
    assert settings.timeout == 90.0
    assert settings.follow_redirects is True


def test_unrelated_prefix_is_ignored(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DOIX_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("OPENALEX_MAX_CONCURRENCY", "1")
    assert DoiSettings().max_concurrency == 2


def test_get_settings_is_cached(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DOI_MAX_CONCURRENCY", "3")
    get_settings.cache_clear()
    assert get_settings().max_concurrency == 3
    monkeypatch.setenv("DOI_MAX_CONCURRENCY", "4")
    assert get_settings().max_concurrency == 3
    get_settings.cache_clear()


def test_user_agent_names_the_package(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert DoiSettings().effective_user_agent().startswith("bibliofabric.doi/")

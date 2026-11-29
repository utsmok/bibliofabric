"""Settings: defaults, environment prefix, cached loader."""

import pytest

from bibliofabric.issn import IssnSettings, get_settings

#: Every ``ISSN_`` variable the settings read, so the suite never
#: depends on the shell.
PREFIX_VARS = [
    "ISSN_TIMEOUT",
    "ISSN_CONNECT_TIMEOUT",
    "ISSN_FOLLOW_REDIRECTS",
    "ISSN_MAX_RETRIES",
    "ISSN_MAX_RETRY_WAIT",
    "ISSN_MAX_REQUESTS_PER_SECOND",
    "ISSN_MAX_CONCURRENCY",
    "ISSN_RATE_LIMITS",
    "ISSN_USER_AGENT",
    "ISSN_MAILTO",
]


@pytest.fixture(autouse=True)
def _clear_prefix_env(monkeypatch):
    """Remove every ``ISSN_`` variable for the duration of one test."""
    for name in PREFIX_VARS:
        monkeypatch.delenv(name, raising=False)


def test_defaults(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    settings = IssnSettings(_env_file=None)
    assert settings.max_requests_per_second == 1.0
    assert settings.max_concurrency == 2
    assert settings.max_retries == 3
    assert settings.timeout == 30.0


def test_environment_prefix(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ISSN_MAX_REQUESTS_PER_SECOND", "0.5")
    monkeypatch.setenv("ISSN_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("ISSN_TIMEOUT", "12")
    settings = IssnSettings(_env_file=None)
    assert settings.max_requests_per_second == 0.5
    assert settings.max_concurrency == 1
    assert settings.timeout == 12.0


def test_unrelated_prefix_is_ignored(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ISSNX_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("OPENALEX_MAX_CONCURRENCY", "1")
    assert IssnSettings(_env_file=None).max_concurrency == 2


def test_get_settings_is_cached(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ISSN_MAX_CONCURRENCY", "3")
    get_settings.cache_clear()
    assert get_settings().max_concurrency == 3
    monkeypatch.setenv("ISSN_MAX_CONCURRENCY", "4")
    assert get_settings().max_concurrency == 3
    get_settings.cache_clear()


def test_user_agent_names_the_package(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert (
        IssnSettings(_env_file=None)
        .effective_user_agent()
        .startswith("bibliofabric.issn/")
    )

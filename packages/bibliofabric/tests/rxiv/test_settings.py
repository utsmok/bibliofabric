"""Settings: defaults, environment prefix, cached loader."""

import pytest

from bibliofabric.rxiv import RxivSettings, get_settings

#: Every ``RXIV_`` variable the settings read, so the suite never
#: depends on the shell.
PREFIX_VARS = [
    "RXIV_TIMEOUT",
    "RXIV_CONNECT_TIMEOUT",
    "RXIV_FOLLOW_REDIRECTS",
    "RXIV_MAX_RETRIES",
    "RXIV_MAX_RETRY_WAIT",
    "RXIV_MAX_REQUESTS_PER_SECOND",
    "RXIV_MAX_CONCURRENCY",
    "RXIV_RATE_LIMITS",
    "RXIV_USER_AGENT",
    "RXIV_MAILTO",
]


@pytest.fixture(autouse=True)
def _clear_prefix_env(monkeypatch):
    """Remove every ``RXIV_`` variable for the duration of one test."""
    for name in PREFIX_VARS:
        monkeypatch.delenv(name, raising=False)


def test_defaults(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    settings = RxivSettings(_env_file=None)
    assert settings.max_requests_per_second == 1.0
    assert settings.max_concurrency == 1
    assert settings.max_retries == 3
    assert settings.timeout == 30.0


def test_environment_prefix(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("RXIV_MAX_REQUESTS_PER_SECOND", "0.5")
    monkeypatch.setenv("RXIV_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("RXIV_TIMEOUT", "12")
    settings = RxivSettings(_env_file=None)
    assert settings.max_requests_per_second == 0.5
    assert settings.max_concurrency == 1
    assert settings.timeout == 12.0


def test_get_settings_is_cached(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("RXIV_MAX_CONCURRENCY", "3")
    get_settings.cache_clear()
    assert get_settings().max_concurrency == 3
    monkeypatch.setenv("RXIV_MAX_CONCURRENCY", "4")
    assert get_settings().max_concurrency == 3
    get_settings.cache_clear()

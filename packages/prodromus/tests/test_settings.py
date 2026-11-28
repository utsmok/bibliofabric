"""Settings: defaults, environment prefix, cached loader."""

import pytest
from prodromus import ProdromusSettings, get_settings

#: Every ``PRODROMUS_`` variable the settings read, so the suite never
#: depends on the shell.
PREFIX_VARS = [
    "PRODROMUS_TIMEOUT",
    "PRODROMUS_CONNECT_TIMEOUT",
    "PRODROMUS_FOLLOW_REDIRECTS",
    "PRODROMUS_MAX_RETRIES",
    "PRODROMUS_MAX_RETRY_WAIT",
    "PRODROMUS_MAX_REQUESTS_PER_SECOND",
    "PRODROMUS_MAX_CONCURRENCY",
    "PRODROMUS_RATE_LIMITS",
    "PRODROMUS_USER_AGENT",
    "PRODROMUS_MAILTO",
]


@pytest.fixture(autouse=True)
def _clear_prefix_env(monkeypatch):
    """Remove every ``PRODROMUS_`` variable for the duration of one test."""
    for name in PREFIX_VARS:
        monkeypatch.delenv(name, raising=False)


def test_defaults(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    settings = ProdromusSettings(_env_file=None)
    assert settings.max_requests_per_second == 1.0
    assert settings.max_concurrency == 1
    assert settings.max_retries == 3
    assert settings.timeout == 30.0


def test_environment_prefix(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PRODROMUS_MAX_REQUESTS_PER_SECOND", "0.5")
    monkeypatch.setenv("PRODROMUS_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("PRODROMUS_TIMEOUT", "12")
    settings = ProdromusSettings(_env_file=None)
    assert settings.max_requests_per_second == 0.5
    assert settings.max_concurrency == 1
    assert settings.timeout == 12.0


def test_get_settings_is_cached(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PRODROMUS_MAX_CONCURRENCY", "3")
    get_settings.cache_clear()
    assert get_settings().max_concurrency == 3
    monkeypatch.setenv("PRODROMUS_MAX_CONCURRENCY", "4")
    assert get_settings().max_concurrency == 3
    get_settings.cache_clear()

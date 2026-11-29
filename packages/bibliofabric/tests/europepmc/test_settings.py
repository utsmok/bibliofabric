"""Settings: defaults, environment prefix, cached loader (both variants)."""

import pytest

from bibliofabric.europepmc import EuropePmcSettings, get_settings

PREFIX_VARS = [
    "EUROPEPMC_TIMEOUT",
    "EUROPEPMC_CONNECT_TIMEOUT",
    "EUROPEPMC_FOLLOW_REDIRECTS",
    "EUROPEPMC_MAX_RETRIES",
    "EUROPEPMC_MAX_RETRY_WAIT",
    "EUROPEPMC_MAX_REQUESTS_PER_SECOND",
    "EUROPEPMC_MAX_CONCURRENCY",
    "EUROPEPMC_RATE_LIMITS",
    "EUROPEPMC_USER_AGENT",
    "EUROPEPMC_MAILTO",
]


@pytest.fixture(autouse=True)
def _clear_environment(monkeypatch):
    for name in PREFIX_VARS:
        monkeypatch.delenv(name, raising=False)


def test_defaults(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    settings = EuropePmcSettings()
    assert settings.max_requests_per_second == 3.0
    assert settings.max_concurrency == 2
    assert settings.max_retries == 3
    assert settings.timeout >= 30.0


def test_environment_prefix(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("EUROPEPMC_MAX_REQUESTS_PER_SECOND", "2.5")
    monkeypatch.setenv("EUROPEPMC_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("EUROPEPMC_TIMEOUT", "45")
    settings = EuropePmcSettings()
    assert settings.max_requests_per_second == 2.5
    assert settings.max_concurrency == 1
    assert settings.timeout == 45.0


def test_unrelated_prefix_is_ignored(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("EUROPEPMCX_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("OPENALEX_MAX_CONCURRENCY", "1")
    assert EuropePmcSettings().max_concurrency == 2


def test_get_settings_is_cached(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("EUROPEPMC_MAX_CONCURRENCY", "2")
    get_settings.cache_clear()
    assert get_settings().max_concurrency == 2
    monkeypatch.setenv("EUROPEPMC_MAX_CONCURRENCY", "3")
    assert get_settings().max_concurrency == 2
    get_settings.cache_clear()


def test_user_agent_names_the_package(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert (
        EuropePmcSettings().effective_user_agent().startswith("bibliofabric.europepmc/")
    )

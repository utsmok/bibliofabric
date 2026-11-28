"""Settings: defaults, environment prefix, cached loader (both variants)."""

import pytest
from orchis import OrchisSettings, get_settings

# Every environment variable the settings read, so the tests never depend on
# the developer's shell or on the credentials other suites export.
PREFIX_VARS = [
    "ORCHIS_ACCESS_TOKEN",
    "ORCHIS_CLIENT_ID",
    "ORCHIS_CLIENT_SECRET",
    "ORCHIS_CONNECT_TIMEOUT",
    "ORCHIS_FOLLOW_REDIRECTS",
    "ORCHIS_MAILTO",
    "ORCHIS_MAX_CONCURRENCY",
    "ORCHIS_MAX_REQUESTS_PER_SECOND",
    "ORCHIS_MAX_RETRIES",
    "ORCHIS_MAX_RETRY_WAIT",
    "ORCHIS_RATE_LIMITS",
    "ORCHIS_TIMEOUT",
    "ORCHIS_USER_AGENT",
]


@pytest.fixture
def clean_env(monkeypatch, tmp_path):
    """Remove every ORCHIS_ variable and move to a directory without .env."""
    for name in PREFIX_VARS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(tmp_path)


def test_defaults(clean_env):
    settings = OrchisSettings()
    assert settings.max_requests_per_second == 4.0
    assert settings.max_concurrency == 4
    assert settings.max_retries == 3
    assert settings.access_token is None
    assert settings.client_id is None
    assert settings.client_secret is None


def test_environment_prefix(monkeypatch, clean_env):
    monkeypatch.setenv("ORCHIS_MAX_REQUESTS_PER_SECOND", "2.5")
    monkeypatch.setenv("ORCHIS_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("ORCHIS_TIMEOUT", "12")
    monkeypatch.setenv("ORCHIS_ACCESS_TOKEN", "token-from-env")
    settings = OrchisSettings()
    assert settings.max_requests_per_second == 2.5
    assert settings.max_concurrency == 1
    assert settings.timeout == 12.0
    assert settings.access_token is not None
    assert settings.access_token.get_secret_value() == "token-from-env"


def test_secrets_do_not_leak_in_repr(clean_env):
    settings = OrchisSettings(
        access_token="held-token", client_id="APP-1", client_secret="app-secret"
    )
    rendered = repr(settings)
    assert "held-token" not in rendered
    assert "app-secret" not in rendered
    assert "APP-1" in rendered


def test_unrelated_prefix_is_ignored(clean_env, monkeypatch):
    monkeypatch.setenv("ORCHISX_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("ALETHECA_MAX_CONCURRENCY", "1")
    assert OrchisSettings().max_concurrency == 4


def test_get_settings_is_cached(monkeypatch, clean_env):
    monkeypatch.setenv("ORCHIS_MAX_CONCURRENCY", "2")
    get_settings.cache_clear()
    assert get_settings().max_concurrency == 2
    monkeypatch.setenv("ORCHIS_MAX_CONCURRENCY", "3")
    assert get_settings().max_concurrency == 2
    get_settings.cache_clear()


def test_user_agent_names_the_package(clean_env):
    assert OrchisSettings().effective_user_agent().startswith("orchis/")

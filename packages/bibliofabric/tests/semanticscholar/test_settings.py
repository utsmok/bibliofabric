"""Settings: defaults, environment prefix, key handling, cached loader."""

import pytest

from bibliofabric.semanticscholar import SemanticScholarSettings, get_settings

PREFIX_VARS = [
    "SEMANTICSCHOLAR_API_KEY",
    "SEMANTICSCHOLAR_CONNECT_TIMEOUT",
    "SEMANTICSCHOLAR_FOLLOW_REDIRECTS",
    "SEMANTICSCHOLAR_MAILTO",
    "SEMANTICSCHOLAR_MAX_CONCURRENCY",
    "SEMANTICSCHOLAR_MAX_RETRIES",
    "SEMANTICSCHOLAR_MAX_REQUESTS_PER_SECOND",
    "SEMANTICSCHOLAR_MAX_RETRY_WAIT",
    "SEMANTICSCHOLAR_RATE_LIMITS",
    "SEMANTICSCHOLAR_TIMEOUT",
    "SEMANTICSCHOLAR_USER_AGENT",
]


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    """Clear every SEMANTICSCHOLAR_ variable so no test reads the shell."""
    for name in PREFIX_VARS:
        monkeypatch.delenv(name, raising=False)


def test_defaults(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    settings = SemanticScholarSettings()
    assert settings.max_requests_per_second == 1.0
    assert settings.max_concurrency == 1
    assert settings.max_retries == 3
    assert settings.api_key is None


def test_environment_prefix(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SEMANTICSCHOLAR_MAX_REQUESTS_PER_SECOND", "2.5")
    monkeypatch.setenv("SEMANTICSCHOLAR_MAX_CONCURRENCY", "4")
    monkeypatch.setenv("SEMANTICSCHOLAR_TIMEOUT", "12")
    monkeypatch.setenv("SEMANTICSCHOLAR_API_KEY", "secret-value")
    settings = SemanticScholarSettings()
    assert settings.max_requests_per_second == 2.5
    assert settings.max_concurrency == 4
    assert settings.timeout == 12.0
    assert settings.api_key is not None
    assert settings.api_key.get_secret_value() == "secret-value"


def test_unrelated_prefix_is_ignored(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SEMANTICSCHOLARX_MAX_CONCURRENCY", "9")
    monkeypatch.setenv("OPENALEX_MAX_CONCURRENCY", "9")
    assert SemanticScholarSettings().max_concurrency == 1


def test_get_settings_is_cached(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SEMANTICSCHOLAR_MAX_CONCURRENCY", "2")
    get_settings.cache_clear()
    assert get_settings().max_concurrency == 2
    monkeypatch.setenv("SEMANTICSCHOLAR_MAX_CONCURRENCY", "3")
    assert get_settings().max_concurrency == 2
    get_settings.cache_clear()


def test_user_agent_names_the_package(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert (
        SemanticScholarSettings()
        .effective_user_agent()
        .startswith("bibliofabric.semanticscholar/")
    )


def test_secret_is_not_exposed_in_repr(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SEMANTICSCHOLAR_API_KEY", "secret-value")
    settings = SemanticScholarSettings()
    assert "secret-value" not in repr(settings)
    assert "secret-value" not in str(settings)

"""Settings: defaults, environment prefix, cached loader (both variants)."""

from bibliofabric.datacite import DataCiteSettings, get_settings

PREFIX_VARS = [
    "DATACITE_CONNECT_TIMEOUT",
    "DATACITE_FOLLOW_REDIRECTS",
    "DATACITE_MAILTO",
    "DATACITE_MAX_CONCURRENCY",
    "DATACITE_MAX_REQUESTS_PER_SECOND",
    "DATACITE_MAX_RETRIES",
    "DATACITE_MAX_RETRY_WAIT",
    "DATACITE_RATE_LIMITS",
    "DATACITE_TIMEOUT",
    "DATACITE_USER_AGENT",
]


def _clear_env(monkeypatch):
    for name in PREFIX_VARS:
        monkeypatch.delenv(name, raising=False)


def test_defaults(monkeypatch, tmp_path):
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)
    settings = DataCiteSettings()
    assert settings.max_requests_per_second == 1.5
    assert settings.max_concurrency == 3
    assert settings.max_retries == 3


def test_environment_prefix(monkeypatch, tmp_path):
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DATACITE_MAX_REQUESTS_PER_SECOND", "0.5")
    monkeypatch.setenv("DATACITE_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("DATACITE_TIMEOUT", "12")
    settings = DataCiteSettings()
    assert settings.max_requests_per_second == 0.5
    assert settings.max_concurrency == 1
    assert settings.timeout == 12.0


def test_unrelated_prefix_is_ignored(monkeypatch, tmp_path):
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DATACITEX_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("OPENALEX_MAX_CONCURRENCY", "1")
    assert DataCiteSettings().max_concurrency == 3


def test_get_settings_is_cached(monkeypatch, tmp_path):
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DATACITE_MAX_CONCURRENCY", "2")
    get_settings.cache_clear()
    assert get_settings().max_concurrency == 2
    monkeypatch.setenv("DATACITE_MAX_CONCURRENCY", "3")
    assert get_settings().max_concurrency == 2
    get_settings.cache_clear()


def test_user_agent_names_the_package(monkeypatch, tmp_path):
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)
    assert (
        DataCiteSettings().effective_user_agent().startswith("bibliofabric.datacite/")
    )

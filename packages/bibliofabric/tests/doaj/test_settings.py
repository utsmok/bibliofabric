"""Settings: defaults, environment prefix, cached loader (both variants)."""

from bibliofabric.doaj import DoajSettings, get_settings

PREFIX_VARS = [
    "DOAJ_CONNECT_TIMEOUT",
    "DOAJ_FOLLOW_REDIRECTS",
    "DOAJ_MAILTO",
    "DOAJ_MAX_CONCURRENCY",
    "DOAJ_MAX_REQUESTS_PER_SECOND",
    "DOAJ_MAX_RETRIES",
    "DOAJ_MAX_RETRY_WAIT",
    "DOAJ_RATE_LIMITS",
    "DOAJ_TIMEOUT",
    "DOAJ_USER_AGENT",
]


def _clear_env(monkeypatch):
    for name in PREFIX_VARS:
        monkeypatch.delenv(name, raising=False)


def test_defaults(monkeypatch, tmp_path):
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)
    settings = DoajSettings()
    assert settings.max_requests_per_second == 1.0
    assert settings.max_concurrency == 2
    assert settings.max_retries == 3


def test_environment_prefix(monkeypatch, tmp_path):
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DOAJ_MAX_REQUESTS_PER_SECOND", "0.5")
    monkeypatch.setenv("DOAJ_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("DOAJ_TIMEOUT", "12")
    settings = DoajSettings()
    assert settings.max_requests_per_second == 0.5
    assert settings.max_concurrency == 1
    assert settings.timeout == 12.0


def test_unrelated_prefix_is_ignored(monkeypatch, tmp_path):
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DOAJX_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("ROR_MAX_CONCURRENCY", "1")
    assert DoajSettings().max_concurrency == 2


def test_get_settings_is_cached(monkeypatch, tmp_path):
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DOAJ_MAX_CONCURRENCY", "2")
    get_settings.cache_clear()
    assert get_settings().max_concurrency == 2
    monkeypatch.setenv("DOAJ_MAX_CONCURRENCY", "3")
    assert get_settings().max_concurrency == 2
    get_settings.cache_clear()


def test_user_agent_names_the_package(monkeypatch, tmp_path):
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)
    assert DoajSettings().effective_user_agent().startswith("bibliofabric.doaj/")

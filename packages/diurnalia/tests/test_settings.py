"""Settings: defaults, environment prefix, cached loader (both variants)."""

from diurnalia import DiurnaliaSettings, get_settings

PREFIX_VARS = [
    "DIURNALIA_CONNECT_TIMEOUT",
    "DIURNALIA_FOLLOW_REDIRECTS",
    "DIURNALIA_MAILTO",
    "DIURNALIA_MAX_CONCURRENCY",
    "DIURNALIA_MAX_REQUESTS_PER_SECOND",
    "DIURNALIA_MAX_RETRIES",
    "DIURNALIA_MAX_RETRY_WAIT",
    "DIURNALIA_RATE_LIMITS",
    "DIURNALIA_TIMEOUT",
    "DIURNALIA_USER_AGENT",
]


def _clear_env(monkeypatch):
    for name in PREFIX_VARS:
        monkeypatch.delenv(name, raising=False)


def test_defaults(monkeypatch, tmp_path):
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)
    settings = DiurnaliaSettings()
    assert settings.max_requests_per_second == 1.0
    assert settings.max_concurrency == 2
    assert settings.max_retries == 3


def test_environment_prefix(monkeypatch, tmp_path):
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DIURNALIA_MAX_REQUESTS_PER_SECOND", "0.5")
    monkeypatch.setenv("DIURNALIA_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("DIURNALIA_TIMEOUT", "12")
    settings = DiurnaliaSettings()
    assert settings.max_requests_per_second == 0.5
    assert settings.max_concurrency == 1
    assert settings.timeout == 12.0


def test_unrelated_prefix_is_ignored(monkeypatch, tmp_path):
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DIURNALIAX_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("RORIFER_MAX_CONCURRENCY", "1")
    assert DiurnaliaSettings().max_concurrency == 2


def test_get_settings_is_cached(monkeypatch, tmp_path):
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DIURNALIA_MAX_CONCURRENCY", "2")
    get_settings.cache_clear()
    assert get_settings().max_concurrency == 2
    monkeypatch.setenv("DIURNALIA_MAX_CONCURRENCY", "3")
    assert get_settings().max_concurrency == 2
    get_settings.cache_clear()


def test_user_agent_names_the_package(monkeypatch, tmp_path):
    _clear_env(monkeypatch)
    monkeypatch.chdir(tmp_path)
    assert DiurnaliaSettings().effective_user_agent().startswith("diurnalia/")

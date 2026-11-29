"""Settings: defaults, environment prefix, cached loader (both variants)."""

import pytest

from bibliofabric.zenodo import ZenodoSettings, get_settings

PREFIX_VARS = [
    "ZENODO_API_TOKEN",
    "ZENODO_MAILTO",
    "ZENODO_MAX_CONCURRENCY",
    "ZENODO_MAX_REQUESTS_PER_SECOND",
    "ZENODO_MAX_RETRIES",
    "ZENODO_MAX_RETRY_WAIT",
    "ZENODO_RATE_LIMITS",
    "ZENODO_TIMEOUT",
    "ZENODO_USER_AGENT",
]


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch, tmp_path):
    """Settings tests read neither the developer's shell nor a ``.env`` file."""
    for name in PREFIX_VARS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(tmp_path)


def test_defaults():
    settings = ZenodoSettings()
    assert settings.max_requests_per_second == 2.0
    assert settings.max_concurrency == 5
    assert settings.max_retries == 3
    assert settings.rate_limits == {"search": 0.5}


def test_explicit_pace_drops_the_per_class_limits():
    """A caller who sets the overall pace alone means it for every request class."""
    settings = ZenodoSettings(_env_file=None, max_requests_per_second=1_000_000.0)
    assert settings.rate_limits == {}
    assert ZenodoSettings(_env_file=None).rate_limits == {"search": 0.5}
    explicit = ZenodoSettings(
        _env_file=None, max_requests_per_second=None, rate_limits={"search": None}
    )
    assert explicit.max_requests_per_second is None
    assert explicit.rate_limits == {"search": None}


def test_environment_prefix(monkeypatch):
    monkeypatch.setenv("ZENODO_MAX_REQUESTS_PER_SECOND", "1.0")
    monkeypatch.setenv("ZENODO_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("ZENODO_TIMEOUT", "12")
    settings = ZenodoSettings()
    assert settings.max_requests_per_second == 1.0
    assert settings.max_concurrency == 1
    assert settings.timeout == 12.0
    assert settings.rate_limits == {}


def test_environment_can_set_the_rate_classes(monkeypatch):
    monkeypatch.setenv("ZENODO_MAX_REQUESTS_PER_SECOND", "1.0")
    monkeypatch.setenv("ZENODO_RATE_LIMITS", '{"search": 0.25}')
    assert ZenodoSettings().rate_limits == {"search": 0.25}


def test_unrelated_prefix_is_ignored(monkeypatch):
    monkeypatch.setenv("ZENODOX_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("OPENALEX_MAX_CONCURRENCY", "1")
    assert ZenodoSettings().max_concurrency == 5


def test_get_settings_is_cached(monkeypatch):
    monkeypatch.setenv("ZENODO_MAX_CONCURRENCY", "2")
    get_settings.cache_clear()
    assert get_settings().max_concurrency == 2
    monkeypatch.setenv("ZENODO_MAX_CONCURRENCY", "3")
    assert get_settings().max_concurrency == 2
    get_settings.cache_clear()


def test_user_agent_names_the_package():
    assert ZenodoSettings().effective_user_agent().startswith("bibliofabric.zenodo/")

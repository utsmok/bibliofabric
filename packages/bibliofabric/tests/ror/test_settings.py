"""Settings: defaults, environment prefix, cached loader (both variants)."""

import pytest

from bibliofabric.ror import RorSettings, get_settings

PREFIX_VARS = [
    "ROR_TIMEOUT",
    "ROR_CONNECT_TIMEOUT",
    "ROR_FOLLOW_REDIRECTS",
    "ROR_MAX_RETRIES",
    "ROR_MAX_RETRY_WAIT",
    "ROR_MAX_REQUESTS_PER_SECOND",
    "ROR_MAX_CONCURRENCY",
    "ROR_RATE_LIMITS",
    "ROR_USER_AGENT",
    "ROR_MAILTO",
]


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch, tmp_path):
    """Settings tests read neither the developer's shell nor a ``.env`` file."""
    for name in PREFIX_VARS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(tmp_path)


def test_defaults():
    settings = RorSettings()
    assert settings.max_requests_per_second == 6.0
    assert settings.max_concurrency == 5
    assert settings.max_retries == 3
    assert settings.rate_limits == {"zenodo": 0.5}


def test_explicit_pace_drops_the_per_class_limits():
    """A caller who sets the overall pace alone means it for every request class."""
    settings = RorSettings(_env_file=None, max_requests_per_second=1_000_000.0)
    assert settings.rate_limits == {}
    assert RorSettings(_env_file=None).rate_limits == {"zenodo": 0.5}
    explicit = RorSettings(
        _env_file=None, max_requests_per_second=None, rate_limits={"zenodo": None}
    )
    assert explicit.max_requests_per_second is None
    assert explicit.rate_limits == {"zenodo": None}


def test_environment_prefix(monkeypatch):
    monkeypatch.setenv("ROR_MAX_REQUESTS_PER_SECOND", "2.5")
    monkeypatch.setenv("ROR_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("ROR_TIMEOUT", "12")
    settings = RorSettings()
    assert settings.max_requests_per_second == 2.5
    assert settings.max_concurrency == 1
    assert settings.timeout == 12.0
    assert settings.rate_limits == {}


def test_environment_can_set_the_rate_classes(monkeypatch):
    monkeypatch.setenv("ROR_MAX_REQUESTS_PER_SECOND", "2.5")
    monkeypatch.setenv("ROR_RATE_LIMITS", '{"zenodo": 0.25}')
    assert RorSettings().rate_limits == {"zenodo": 0.25}


def test_environment_sets_the_shared_fields(monkeypatch):
    monkeypatch.setenv("ROR_MAX_RETRIES", "0")
    monkeypatch.setenv("ROR_USER_AGENT", "custom/9")
    monkeypatch.setenv("ROR_MAILTO", "team@example.org")
    settings = RorSettings()
    assert settings.max_retries == 0
    assert settings.effective_user_agent() == "custom/9"
    assert settings.mailto == "team@example.org"


def test_unrelated_prefix_is_ignored(monkeypatch):
    monkeypatch.setenv("RORX_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("OPENALEX_MAX_CONCURRENCY", "1")
    assert RorSettings().max_concurrency == 5


def test_get_settings_is_cached(monkeypatch):
    monkeypatch.setenv("ROR_MAX_CONCURRENCY", "2")
    get_settings.cache_clear()
    assert get_settings().max_concurrency == 2
    monkeypatch.setenv("ROR_MAX_CONCURRENCY", "3")
    assert get_settings().max_concurrency == 2
    get_settings.cache_clear()


def test_user_agent_names_the_package():
    assert RorSettings().effective_user_agent().startswith("bibliofabric.ror/")

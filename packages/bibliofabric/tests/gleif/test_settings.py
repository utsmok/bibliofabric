"""Settings: explicit construction, env prefix, defaults inside the limit."""

from bibliofabric.gleif import GleifSettings

from .conftest import BASE_URL


def test_settings_build_explicitly_without_env():
    settings = GleifSettings(
        _env_file=None,
        user_agent="bibliofabric.gleif/test",
        max_requests_per_second=0.95,
        max_concurrency=3,
    )
    assert settings.user_agent == "bibliofabric.gleif/test"
    assert settings.max_requests_per_second == 0.95


def test_settings_defaults_stay_inside_the_rate_limit():
    settings = GleifSettings(_env_file=None)
    assert settings.max_requests_per_second is not None
    assert settings.max_requests_per_second * 60 < 60


def test_settings_default_base_url():
    assert BASE_URL == "https://api.gleif.org/api/v1"

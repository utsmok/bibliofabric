"""Settings defaults and environment handling (no I/O)."""

from bibliofabric.base import BaseSettings


def test_defaults_match_the_documented_pace():
    settings = BaseSettings(_env_file=None, api_key=None)
    assert settings.max_requests_per_second == 1.0
    assert settings.max_concurrency == 1
    assert settings.api_key is None


def test_env_prefix_is_base():
    assert BaseSettings.model_config["env_prefix"] == "BASE_"


def test_api_key_is_explicit_and_typed():
    settings = BaseSettings(_env_file=None, api_key="sekret")
    assert settings.api_key == "sekret"

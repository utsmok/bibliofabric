"""Settings resolution: env prefix, explicit overrides, forced keyless mode."""

from bibliofabric.core import CoreClient, CoreSettings

from .conftest import BASE_URL


def test_env_prefix_reads_core_api_key(monkeypatch):
    monkeypatch.setenv("CORE_API_KEY", "from-env")
    settings = CoreSettings(_env_file=None)
    assert settings.api_key is not None
    assert settings.api_key.get_secret_value() == "from-env"


def test_explicit_api_key_wins_over_env(monkeypatch):
    monkeypatch.setenv("CORE_API_KEY", "from-env")
    settings = CoreSettings(_env_file=None, api_key="explicit")
    assert settings.api_key is not None
    assert settings.api_key.get_secret_value() == "explicit"


def test_default_pace_is_documented_cap():
    settings = CoreSettings(_env_file=None)
    assert settings.max_requests_per_second == 0.15
    assert settings.max_concurrency == 1


def test_empty_api_key_forces_keyless(monkeypatch):
    monkeypatch.setenv("CORE_API_KEY", "from-env")
    client = CoreClient(settings=CoreSettings(_env_file=None, api_key=""))
    assert client.base_url == BASE_URL

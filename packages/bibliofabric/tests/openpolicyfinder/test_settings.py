"""Settings defaults, the environment prefix, and credential handling."""

from bibliofabric.openpolicyfinder import OpenPolicyFinderSettings


def test_defaults_have_no_pace_and_no_credentials():
    settings = OpenPolicyFinderSettings(_env_file=None, api_key=None, mailto=None)
    assert settings.api_key is None
    assert settings.max_requests_per_second is None
    assert settings.max_concurrency == 10


def test_env_prefix_is_openpolicyfinder(monkeypatch):
    monkeypatch.setenv("OPENPOLICYFINDER_API_KEY", "env-key")
    settings = OpenPolicyFinderSettings(_env_file=None, mailto=None)
    assert settings.api_key is not None
    assert settings.api_key.get_secret_value() == "env-key"


def test_explicit_key_beats_environment(monkeypatch):
    monkeypatch.setenv("OPENPOLICYFINDER_API_KEY", "env-key")
    settings = OpenPolicyFinderSettings(_env_file=None, api_key="explicit", mailto=None)
    assert settings.api_key is not None
    assert settings.api_key.get_secret_value() == "explicit"


def test_key_is_hidden_from_repr():
    settings = OpenPolicyFinderSettings(_env_file=None, api_key="secret", mailto=None)
    assert "secret" not in repr(settings)

"""Settings defaults and the environment prefix."""

from bibliofabric.figshare import FigshareSettings


def test_defaults_are_fast_and_credentialess():
    settings = FigshareSettings(_env_file=None, api_token=None, mailto=None)
    assert settings.api_token is None
    assert settings.max_requests_per_second == 0.9
    assert settings.max_concurrency == 4


def test_env_prefix_is_figshare(monkeypatch):
    monkeypatch.setenv("FIGSHARE_API_TOKEN", "env-token")
    settings = FigshareSettings(_env_file=None, mailto=None, user_agent=None)
    assert settings.api_token == "env-token"


def test_explicit_token_beats_environment(monkeypatch):
    monkeypatch.setenv("FIGSHARE_API_TOKEN", "env-token")
    settings = FigshareSettings(_env_file=None, api_token="explicit", mailto=None)
    assert settings.api_token == "explicit"

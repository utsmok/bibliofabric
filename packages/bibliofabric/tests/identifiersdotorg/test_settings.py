"""Settings defaults and environment prefix."""

from bibliofabric.identifiersdotorg import IdentifiersDotOrgSettings


def test_defaults_are_explicit():
    settings = IdentifiersDotOrgSettings(_env_file=None, mailto=None)
    assert settings.max_requests_per_second == 1.0
    assert settings.max_concurrency == 2
    assert settings.timeout == 30.0
    assert settings.follow_redirects is False


def test_env_prefix_is_identifiersdotorg(monkeypatch):
    monkeypatch.setenv("IDENTIFIERSDOTORG_MAX_REQUESTS_PER_SECOND", "0.5")
    settings = IdentifiersDotOrgSettings(_env_file=None, mailto=None)
    assert settings.max_requests_per_second == 0.5

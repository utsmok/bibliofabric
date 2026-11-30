"""Settings defaults: the anonymous pace of the archive API."""

from bibliofabric.softwareheritage import SoftwareHeritageSettings


def test_default_pace_is_one_request_every_30_seconds():
    settings = SoftwareHeritageSettings(_env_file=None)
    assert settings.max_requests_per_second == 1 / 30
    assert settings.max_concurrency == 1


def test_environment_overrides_the_pace(monkeypatch):
    monkeypatch.setenv("SOFTWAREHERITAGE_MAX_REQUESTS_PER_SECOND", "0.5")
    settings = SoftwareHeritageSettings(_env_file=None)
    assert settings.max_requests_per_second == 0.5


def test_settings_are_explicit_in_tests():
    settings = SoftwareHeritageSettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        timeout=5.0,
    )
    assert settings.max_retries == 0

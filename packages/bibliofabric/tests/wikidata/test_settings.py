"""Settings: defaults, environment prefix, rate classes, cached loader."""

from bibliofabric.wikidata import WikidataSettings, get_settings

PREFIX_VARS = [
    "WIKIDATA_CONNECT_TIMEOUT",
    "WIKIDATA_FOLLOW_REDIRECTS",
    "WIKIDATA_MAILTO",
    "WIKIDATA_MAX_CONCURRENCY",
    "WIKIDATA_MAX_RETRIES",
    "WIKIDATA_MAX_REQUESTS_PER_SECOND",
    "WIKIDATA_MAX_RETRY_WAIT",
    "WIKIDATA_RATE_LIMITS",
    "WIKIDATA_TIMEOUT",
    "WIKIDATA_USER_AGENT",
]


def test_defaults(monkeypatch, tmp_path):
    for name in PREFIX_VARS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(tmp_path)
    settings = WikidataSettings()
    assert settings.max_requests_per_second == 2.0
    assert settings.rate_limits == {"sparql": 0.5}
    assert settings.max_retries == 3


def test_max_concurrency_reads_the_environment(monkeypatch, tmp_path):
    """The default and the variable share the value 1, so the assertion
    reads the variable explicitly to stay meaningful."""
    for name in PREFIX_VARS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("WIKIDATA_MAX_CONCURRENCY", "1")
    assert WikidataSettings().max_concurrency == 1
    assert WikidataSettings.model_fields["max_concurrency"].default == 1


def test_environment_prefix(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("WIKIDATA_MAX_REQUESTS_PER_SECOND", "1.0")
    monkeypatch.setenv("WIKIDATA_MAX_CONCURRENCY", "2")
    monkeypatch.setenv("WIKIDATA_TIMEOUT", "12")
    settings = WikidataSettings()
    assert settings.max_requests_per_second == 1.0
    assert settings.max_concurrency == 2
    assert settings.timeout == 12.0


def test_sparql_rate_class_override(monkeypatch):
    monkeypatch.delenv("WIKIDATA_RATE_LIMITS", raising=False)
    settings = WikidataSettings(_env_file=None, rate_limits={"sparql": 0.2})
    assert settings.rate_limits == {"sparql": 0.2}


def test_unrelated_prefix_is_ignored(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("WIKIDATA_MAX_CONCURRENCY", raising=False)
    monkeypatch.setenv("WIKIDATAX_MAX_CONCURRENCY", "1")
    monkeypatch.setenv("OPENALEX_MAX_CONCURRENCY", "1")
    assert WikidataSettings().max_concurrency == 1


def test_get_settings_is_cached(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("WIKIDATA_MAX_CONCURRENCY", "2")
    get_settings.cache_clear()
    assert get_settings().max_concurrency == 2
    monkeypatch.setenv("WIKIDATA_MAX_CONCURRENCY", "3")
    assert get_settings().max_concurrency == 2
    get_settings.cache_clear()


def test_user_agent_names_the_package(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("WIKIDATA_USER_AGENT", raising=False)
    assert (
        WikidataSettings().effective_user_agent().startswith("bibliofabric.wikidata/")
    )

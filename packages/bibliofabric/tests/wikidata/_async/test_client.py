"""Client-level behaviour: constructor shortcuts and default headers."""

from bibliofabric.wikidata import WikidataClient
from bibliofabric.wikidata.dialect import SPARQL_SCHOLARLY_BASE_URL

from ..conftest import entities_envelope, entity, sparql_envelope


async def test_mailto_reaches_the_user_agent(httpx_mock, settings):
    httpx_mock.add_response(json=entities_envelope(entity()))
    # ``user_agent`` set replaces the whole header, mailto included.
    quiet = settings.model_copy(update={"user_agent": None})

    async with WikidataClient(settings=quiet, mailto="x@example.org") as client:
        await client.entities.get("Q42")

    request = httpx_mock.get_requests()[0]
    assert "x@example.org" in request.headers["user-agent"]


async def test_explicit_mailto_overrides_the_settings_value(httpx_mock, settings):
    httpx_mock.add_response(json=entities_envelope(entity()))
    quiet = settings.model_copy(
        update={"user_agent": None, "mailto": "settings@example.org"}
    )

    async with WikidataClient(settings=quiet, mailto="kw@example.org") as client:
        await client.entities.get("Q42")

    request = httpx_mock.get_requests()[0]
    assert "kw@example.org" in request.headers["user-agent"]
    assert "settings@example.org" not in request.headers["user-agent"]


async def test_sparql_base_url_override_targets_the_scholarly_endpoint(
    httpx_mock, settings
):
    httpx_mock.add_response(json=sparql_envelope([]))
    async with WikidataClient(
        settings=settings, sparql_base_url=SPARQL_SCHOLARLY_BASE_URL
    ) as client:
        await client.sparql.query("ASK { wd:Q42 wdt:P31 wd:Q5 . }")

    request = httpx_mock.get_requests()[-1]
    assert request.url.host == "query-scholarly.wikidata.org"
    assert request.url.path == "/sparql"


async def test_default_sparql_base_url_stays_on_the_main_host(httpx_mock, settings):
    httpx_mock.add_response(json=sparql_envelope([]))
    async with WikidataClient(settings=settings) as client:
        await client.sparql.query("ASK { wd:Q42 wdt:P31 wd:Q5 . }")

    assert httpx_mock.get_requests()[-1].url.host == "query.wikidata.org"

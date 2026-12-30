"""Client-level behaviour: constructor shortcuts, default headers, and retries."""

import httpx
import pytest

from bibliofabric import APIError, NotFoundError, RateLimitError
from bibliofabric.wikidata import WikidataClient
from bibliofabric.wikidata.dialect import SPARQL_SCHOLARLY_BASE_URL
from bibliofabric.wikidata.unwrapper import TRANSIENT_ERROR_CODES

from ..conftest import (
    entities_envelope,
    entity,
    search_envelope,
    search_result,
    sparql_envelope,
)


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


@pytest.mark.parametrize("code", sorted(TRANSIENT_ERROR_CODES))
async def test_transient_http_200_error_retries_and_recovers(
    httpx_mock, settings, code: str
):
    httpx_mock.add_response(
        json={"error": {"code": code, "info": "Search backend is currently too busy."}},
        headers={"Retry-After": "0", "MediaWiki-API-Error": code},
    )
    httpx_mock.add_response(
        json=search_envelope([search_result("Q42", "Douglas Adams")])
    )
    retrying = settings.model_copy(update={"max_retries": 2, "max_retry_wait": 0.01})

    seen: list[httpx.Response] = []
    async with WikidataClient(settings=retrying) as client:
        client.add_response_listener(seen.append)
        page = await client.entities.search(query="Douglas Adams")

    assert len(seen) == 2
    assert [hit.id for hit in page.results] == ["Q42"]
    assert len(httpx_mock.get_requests()) == 2


async def test_transient_http_200_error_raises_rate_limit_when_retries_exhausted(
    httpx_mock, settings
):
    error_body = {
        "error": {
            "code": "cirrussearch-too-busy-error",
            "info": "Search is currently too busy. Please try again later.",
        }
    }
    for _ in range(3):
        httpx_mock.add_response(
            json=error_body,
            headers={
                "Retry-After": "0",
                "MediaWiki-API-Error": "cirrussearch-too-busy-error",
            },
        )
    retrying = settings.model_copy(update={"max_retries": 2, "max_retry_wait": 0.01})

    async with WikidataClient(settings=retrying) as client:
        with pytest.raises(RateLimitError, match="cirrussearch-too-busy-error") as exc:
            await client.entities.search(query="Douglas Adams")

    assert len(httpx_mock.get_requests()) == 3
    assert exc.value.request is not None
    assert exc.value.response is not None
    assert exc.value.response.status_code == 200


@pytest.mark.parametrize(
    ("code", "expected_exc"),
    [
        ("no-such-entity", NotFoundError),
        ("badinteger", APIError),
    ],
)
async def test_non_transient_http_200_error_does_not_retry(
    httpx_mock, settings, code: str, expected_exc: type[APIError]
):
    httpx_mock.add_response(
        json={"error": {"code": code, "info": "Permanent Action API error."}},
        headers={"MediaWiki-API-Error": code},
    )
    retrying = settings.model_copy(update={"max_retries": 2, "max_retry_wait": 0.01})

    async with WikidataClient(settings=retrying) as client:
        with pytest.raises(expected_exc, match=code):
            await client.entities.get("Q42")

    assert len(httpx_mock.get_requests()) == 1


async def test_non_json_http_200_response_is_untouched(httpx_mock, settings):
    httpx_mock.add_response(
        text="@prefix wd: <http://www.wikidata.org/entity/> .",
        headers={"Content-Type": "text/turtle"},
    )
    retrying = settings.model_copy(update={"max_retries": 2, "max_retry_wait": 0.01})

    async with WikidataClient(settings=retrying) as client:
        doc = await client.entity_data.get("Q42", output_format="ttl")

    assert doc.document is not None
    assert doc.document.text.startswith("@prefix wd:")
    assert len(httpx_mock.get_requests()) == 1

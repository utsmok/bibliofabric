"""Outgoing request shape: paths, query parameters, POST bodies, auth."""

import json
from pathlib import Path

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.core import CoreClient, CoreSettings, JournalStats, Work

from ..conftest import load_fixture

WORK = load_fixture("work.json")
SEARCH = load_fixture("works_search.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_search_uses_trailing_slash_path_and_offset_paging(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH)
    page = await client.works.search(query="attention", page_size=2)
    assert page.total == 2
    request = last_request(httpx_mock)
    assert request.url.path == "/v3/search/works/"
    assert dict(request.url.params) == {"q": "attention", "limit": "2", "offset": "0"}


async def test_search_maps_page_to_offset(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH)
    await client.works.search(query="attention", page_size=2, page=3)
    assert last_params(httpx_mock)["offset"] == "4"


async def test_search_requires_query(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="requires a query"):
        await client.works.search()


async def test_search_rejects_sort_and_cursor(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="sorting"):
        await client.works.search(query="x", sort="yearPublished:desc")
    with pytest.raises(ConfigurationError, match="cursor paging"):
        await client.works.search(query="x", cursor="abc")


async def test_search_requires_query_on_count_and_iterate(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="requires a query"):
        await client.works.count()
    with pytest.raises(ConfigurationError, match="requires a query"):
        [record async for record in client.works.iterate()]


async def test_search_post_sends_native_typed_body(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH)
    page = await client.works.search_post(query="attention", page_size=2, offset=4)
    assert page.total == 2
    request = last_request(httpx_mock)
    assert request.url.path == "/v3/search/works"
    assert json.loads(request.read()) == {"q": "attention", "limit": 2, "offset": 4}


async def test_search_post_carries_stats(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH)
    await client.works.search_post(query="x", stats=True)
    assert json.loads(last_request(httpx_mock).read())["stats"] is True


async def test_search_post_requires_query(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="requires a query"):
        await client.works.search_post(query="")


async def test_search_post_rejects_offset_over_ceiling(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="max_offset"):
        await client.works.search_post(query="x", offset=10_001)


async def test_aggregate_posts_to_the_aggregate_route(client, httpx_mock):
    httpx_mock.add_response(
        json={"totalHits": 1, "limit": 0, "offset": 0, "results": []}
    )
    body = await client.works.aggregate(query="x", sort="yearPublished:desc")
    assert isinstance(body, dict)
    request = last_request(httpx_mock)
    assert request.url.path == "/v3/search/works/aggregate"
    assert json.loads(request.read())["stats"] is True


async def test_get_uses_the_work_path(client, httpx_mock):
    httpx_mock.add_response(json=WORK)
    work = await client.works.get("8848131")
    assert work.id == 8848131
    assert work.title == WORK["title"]
    assert last_request(httpx_mock).url.path == "/v3/works/8848131"


async def test_stats_hits_the_stats_path(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("work_stats.json"))
    stats = await client.works.stats(8848131)
    assert stats.id == 8848131
    assert last_request(httpx_mock).url.path == "/v3/works/8848131/stats"


async def test_work_outputs_returns_output_models(client, httpx_mock):
    httpx_mock.add_response(json=[load_fixture("output.json")])
    outputs = await client.works.outputs(8848131)
    assert len(outputs) == 1
    assert last_request(httpx_mock).url.path == "/v3/works/8848131/outputs"


async def test_work_outputs_tolerates_single_object(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("output.json"))
    outputs = await client.works.outputs(8848131)
    assert outputs[0].id == 597924503


async def test_works_download_streams_to_dest(client, httpx_mock, tmp_path):
    httpx_mock.add_response(content=b"%PDF-1.4 fake")
    dest = tmp_path / "work.pdf"
    result = await client.works.download(8848131, dest)
    assert result == dest
    assert dest.read_bytes() == b"%PDF-1.4 fake"
    request = last_request(httpx_mock)
    assert request.url.path == "/v3/works/8848131/download"
    assert request.headers["accept"] == "application/pdf"


async def test_works_download_rejects_bad_format(client, httpx_mock, tmp_path):
    with pytest.raises(ConfigurationError, match="output_format"):
        await client.works.download(8848131, tmp_path / "x", output_format="docx")
    with pytest.raises(ConfigurationError, match="accept"):
        await client.works.download(8848131, tmp_path / "x", accept="text/plain")


async def test_tei_returns_parsed_xml(client, httpx_mock):
    tei_body = (Path(__file__).parents[1] / "fixtures" / "work.tei.xml").read_bytes()
    httpx_mock.add_response(content=tei_body)
    root = await client.works.tei(8848131)
    assert root.tag.endswith("TEI")
    assert last_request(httpx_mock).url.path == "/v3/works/tei/8848131"


async def test_batch_get_is_disabled(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.works.batch_get(["8848131"])


async def test_keyed_client_sends_bearer_header(client, httpx_mock):
    httpx_mock.add_response(json=WORK)
    await client.works.get("8848131")
    assert last_request(httpx_mock).headers["authorization"] == "Bearer test-key"


async def test_keyless_client_sends_no_authorization_header(keyless_client, httpx_mock):
    httpx_mock.add_response(json=WORK)
    await keyless_client.works.get("8848131")
    assert "authorization" not in last_request(httpx_mock).headers


async def test_validate_children_skip_without_failures_list(client, httpx_mock):
    httpx_mock.add_response(json=[{"id": 1}, {"id": "not-an-int"}])
    outputs = await client.works.outputs(8848131, on_error="skip")
    assert len(outputs) == 1
    assert outputs[0].id == 1


async def test_discovery_and_recommendations_unsupported_and_omit_year(
    client, httpx_mock
):
    for resource in (client.discovery, client.recommendations):
        for method in ("search", "collect", "first", "count"):
            with pytest.raises(ConfigurationError):
                await getattr(resource, method)()
        with pytest.raises(ConfigurationError):
            resource.iterate()
        with pytest.raises(ConfigurationError):
            await resource.get("1")
        with pytest.raises(ConfigurationError):
            await resource.exists("1")
        with pytest.raises(ConfigurationError):
            await resource.batch_get(["1"])

    httpx_mock.add_response(json={"fullTextLink": "https://example.org/a.pdf"})
    await client.discovery.find(doi="10.1234/abc")
    assert "year" not in json.loads(last_request(httpx_mock).content)


def test_journal_stats_identifier_str_and_safe_lists():
    stats = JournalStats.model_validate({"identifier": "issn:1234-5678"})
    assert stats.identifier == "issn:1234-5678"
    work = Work.model_validate(
        {
            "id": 1,
            "authors": None,
            "links": None,
            "identifiers": None,
            "journals": None,
            "references": None,
        }
    )
    assert work.authors == []
    assert work.links == []


async def test_blank_ids_rejected_and_quoted_in_subroutes(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.works.stats("  ")
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.outputs.stats("")
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.journals.stats(" ")

    httpx_mock.add_response(json={"identifier": "issn:1234-5678"})
    await client.journals.stats("issn:1234/5678")
    assert last_request(httpx_mock).url.raw_path.endswith(
        b"/journals/issn%3A1234%2F5678/stats"
    )


async def test_discovery_and_recommendations_retry_their_read_only_posts(httpx_mock):
    """The read-only POST routes retry like GET, unlike a default POST."""
    retrying_settings = CoreSettings(
        _env_file=None,
        api_key="test-key",
        connect_timeout=None,
        follow_redirects=False,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=1,
        max_retry_wait=0.0,
        timeout=5.0,
        user_agent=None,
        mailto=None,
    )
    async with CoreClient(settings=retrying_settings) as retry_client:
        httpx_mock.add_response(method="POST", status_code=503)
        httpx_mock.add_response(method="POST", json={"fullTextLink": "https://x/a"})
        result = await retry_client.discovery.find(doi="10.1234/abc")
        assert result.full_text_link == "https://x/a"
        assert len(httpx_mock.get_requests(method="POST")) == 2

        httpx_mock.add_response(method="POST", status_code=503)
        httpx_mock.add_response(method="POST", json={"id": 1})
        output = await retry_client.recommendations.find(text="topic")
        assert output.id == 1
        assert len(httpx_mock.get_requests(method="POST")) == 4

"""Outgoing request shape: paths, params, headers, paging, guards."""

from typing import Any

import httpx
import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError
from bibliofabric.zenodo import ZenodoClient, ZenodoSettings

from ..conftest import (
    COMMUNITY_SLUG,
    CONCEPT_ID,
    RECORD_ID,
    envelope,
    load_fixture,
    old_record,
    record,
)

RECORD_PAYLOAD = load_fixture("record.json")
SEARCH_PAGE = load_fixture("search_page.json")
VERSIONS_PAGE = load_fixture("versions_page.json")
FILES_LISTING = load_fixture("files_list.json")
COMMUNITY_PAYLOAD = load_fixture("community.json")
COMMUNITIES_PAGE = load_fixture("communities_page.json")
COMMUNITY_RECORDS_PAGE = load_fixture("community_records_page.json")
NOT_FOUND = load_fixture("notfound.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_get_sends_bare_id_json_accept_and_user_agent(client, httpx_mock):
    httpx_mock.add_response(json=RECORD_PAYLOAD)
    got = await client.records.get(RECORD_ID)
    assert got.id == RECORD_ID
    request = last_request(httpx_mock)
    assert request.method == "GET"
    assert request.url.path == f"/api/records/{RECORD_ID}"
    assert request.headers["accept"] == "application/json"
    assert request.headers["user-agent"].startswith("bibliofabric.zenodo/")


async def test_get_accepts_doi_and_url_spellings(client, httpx_mock):
    for value in (
        "10.5281/zenodo.24378467",
        "https://zenodo.org/records/24378467",
        f"https://zenodo.org/api/records/{RECORD_ID}",
    ):
        httpx_mock.add_response(json=RECORD_PAYLOAD)
        await client.records.get(value)
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == [f"/api/records/{RECORD_ID}"] * 3


async def test_get_not_found_raises(client, httpx_mock):
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    with pytest.raises(NotFoundError):
        await client.records.get(99999999)


async def test_exists_uses_head(client, httpx_mock):
    httpx_mock.add_response(status_code=200)
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    assert await client.records.exists(RECORD_ID) is True
    assert await client.records.exists(99999999) is False
    assert [r.method for r in httpx_mock.get_requests()] == ["HEAD", "HEAD"]


async def test_search_sends_query_sort_filters_and_switches(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE)
    page = await client.records.search(
        {"type": "dataset"},
        query="communities:ror-data",
        sort="mostrecent",
        page=2,
        page_size=10,
        all_versions=True,
    )
    assert page.total == SEARCH_PAGE["hits"]["total"]
    assert last_params(httpx_mock) == {
        "type": "dataset",
        "q": "communities:ror-data",
        "sort": "mostrecent",
        "page": "2",
        "size": "10",
        "all_versions": "true",
    }


async def test_search_defaults_to_page_one_and_default_size(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE)
    await client.records.search()
    assert last_params(httpx_mock) == {"page": "1", "size": "25"}


async def test_search_page_size_is_clamped_to_25(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE)
    await client.records.search(page_size=100)
    assert last_params(httpx_mock)["size"] == "25"


async def test_deep_page_is_rejected_without_request(client, httpx_mock):
    """Page 401 would cross the 10,000-record Elasticsearch window."""
    with pytest.raises(ConfigurationError, match="offset window cap"):
        await client.records.search(page=401, page_size=25)
    assert not httpx_mock.get_requests()


async def test_last_full_window_page_is_sent(client, httpx_mock):
    """Page 400 ends at record 10,000 and stays inside the window."""
    httpx_mock.add_response(json={"hits": {"hits": [], "total": 0}})
    await client.records.search(page=400, page_size=25)
    params = httpx_mock.get_requests()[0].url.params
    assert params["page"] == "400"
    assert params["size"] == "25"


@pytest.mark.parametrize("kwargs", [{"select": ["id"]}, {"cursor": "*"}])
async def test_unsupported_options_raise_without_request(client, httpx_mock, kwargs):
    with pytest.raises(ConfigurationError):
        await client.records.search(**kwargs)
    assert not httpx_mock.get_requests()


async def test_unknown_sort_raises_without_request(client, httpx_mock):
    """Zenodo answers an unknown sort with HTTP 400; the client checks first."""
    with pytest.raises(ConfigurationError, match="sort must be one of"):
        await client.records.search(query="zenodo", sort="bogus")
    assert not httpx_mock.get_requests()


async def test_count_reads_hits_total(client, httpx_mock):
    httpx_mock.add_response(json=envelope([], total=3))
    assert await client.records.count(query="communities:ror-data") == 3
    assert last_params(httpx_mock) == {
        "q": "communities:ror-data",
        "size": "1",
        "page": "1",
    }


async def test_iterate_walks_pages_until_total(client, httpx_mock):
    first = [record(RECORD_ID)]
    second = [record(5534443, conceptrecid=CONCEPT_ID)]
    httpx_mock.add_response(json=envelope(first, total=2))
    httpx_mock.add_response(json=envelope(second, total=2))
    pages = []
    records = [
        item
        async for item in client.records.iterate(
            query="communities:ror-data", on_page=lambda n, _: pages.append(n)
        )
    ]
    assert [item.id for item in records] == [RECORD_ID, 5534443]
    assert pages == [1, 2]
    assert last_params(httpx_mock)["page"] == "2"


async def test_iterate_limit_stops_early(client, httpx_mock):
    httpx_mock.add_response(json=envelope([record(RECORD_ID)], total=99))
    records = [
        item
        async for item in client.records.iterate(query="zenodo", page_size=1, limit=1)
    ]
    assert [item.id for item in records] == [RECORD_ID]
    assert len(httpx_mock.get_requests()) == 1


async def test_collect_and_first_send_all_versions(client, httpx_mock):
    httpx_mock.add_response(json=envelope([record()], total=1))
    collected = await client.records.collect(query="zenodo", all_versions=True)
    assert [item.id for item in collected] == [RECORD_ID]
    assert last_params(httpx_mock)["all_versions"] == "true"
    httpx_mock.add_response(json=envelope([record()], total=1))
    first = await client.records.first(query="zenodo", all_versions=True)
    assert first is not None and first.id == RECORD_ID
    assert last_params(httpx_mock)["all_versions"] == "true"


async def test_versions_requests_the_versions_route(client, httpx_mock):
    httpx_mock.add_response(json=VERSIONS_PAGE)
    page = await client.records.versions(RECORD_ID, page=1, page_size=2)
    assert page.total == VERSIONS_PAGE["hits"]["total"]
    assert [item.id for item in page.results] == [
        VERSIONS_PAGE["hits"]["hits"][0]["id"],
        VERSIONS_PAGE["hits"]["hits"][1]["id"],
    ]
    assert last_params(httpx_mock) == {"page": "1", "size": "2"}
    assert last_request(httpx_mock).url.path == f"/api/records/{RECORD_ID}/versions"


async def test_versions_rejects_bad_on_error(client, httpx_mock):
    bad: Any = "nope"
    with pytest.raises(ConfigurationError, match="on_error"):
        await client.records.versions(RECORD_ID, on_error=bad)
    assert not httpx_mock.get_requests()


async def test_latest_requests_versions_latest(client, httpx_mock):
    httpx_mock.add_response(json=old_record())
    got = await client.records.latest(5534443)
    assert got.id == VERSIONS_PAGE["hits"]["hits"][0]["id"]
    request = last_request(httpx_mock)
    assert request.url.path == "/api/records/5534443/versions/latest"


async def test_files_reads_the_files_route(client, httpx_mock):
    httpx_mock.add_response(json=FILES_LISTING)
    files = await client.records.files(RECORD_ID)
    assert files.filenames == ["v2.16-2026-11-19-ror-data.zip"]
    assert last_request(httpx_mock).url.path == f"/api/records/{RECORD_ID}/files"


async def test_download_file_streams_to_disk(client, httpx_mock, tmp_path):
    payload = b"PK\x03\x04" + bytes(range(256)) * 8
    httpx_mock.add_response(content=payload)
    target = await client.records.download_file(
        RECORD_ID, "ror data.zip", tmp_path / "nested" / "ror.zip"
    )
    assert target.read_bytes() == payload
    request = last_request(httpx_mock)
    assert request.url.raw_path.decode() == (
        f"/api/records/{RECORD_ID}/files/ror%20data.zip/content"
    )


async def test_download_file_requests_file_content(client, httpx_mock, tmp_path):
    """The download follows redirects and keeps the client's JSON Accept.

    Zenodo's ``/content`` route answers 406 to ``application/octet-stream``
    and serves the bytes to the client's default ``Accept: application/json``
    (verified live 2026-11-29).
    """
    payload = b"%PDF-1.4 tiny"
    httpx_mock.add_response(
        status_code=302,
        headers={"Location": f"https://zenodo.org/api/records/{RECORD_ID}/files/x"},
    )
    httpx_mock.add_response(content=payload)
    target = await client.records.download_file(RECORD_ID, "x", tmp_path / "x.pdf")
    assert target.read_bytes() == payload
    request = last_request(httpx_mock)
    assert request.headers["accept"] == "application/json"
    assert [r.url.path for r in httpx_mock.get_requests()] == [
        f"/api/records/{RECORD_ID}/files/x/content",
        f"/api/records/{RECORD_ID}/files/x",
    ]


async def test_get_rejects_non_object_bodies(client, httpx_mock):
    """A JSON array instead of a record is an upstream error, not an empty model."""
    httpx_mock.add_response(json=[1, 2])
    with pytest.raises(APIError, match="list instead of a JSON object") as error:
        await client.records.get(RECORD_ID)
    assert error.value.response is not None
    assert error.value.response.status_code == 200


async def test_latest_rejects_non_object_bodies(client, httpx_mock):
    httpx_mock.add_response(json=["nope"])
    with pytest.raises(APIError, match="list instead of a JSON object") as error:
        await client.records.latest(5534443)
    assert error.value.response is not None


async def test_download_file_rejects_blank_key(client, httpx_mock, tmp_path):
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.records.download_file(RECORD_ID, "  ", tmp_path / "x")
    assert not httpx_mock.get_requests()


async def test_communities_search_sends_q(client, httpx_mock):
    httpx_mock.add_response(json=COMMUNITIES_PAGE)
    page = await client.communities.search(query="data curation", page_size=2)
    assert page.total == COMMUNITIES_PAGE["hits"]["total"]
    assert last_params(httpx_mock) == {"q": "data curation", "size": "2", "page": "1"}
    assert last_request(httpx_mock).url.path == "/api/communities"


async def test_communities_get_accepts_url_spelling(client, httpx_mock):
    httpx_mock.add_response(json=COMMUNITY_PAYLOAD)
    got = await client.communities.get("https://zenodo.org/communities/ror-data")
    assert got.slug == COMMUNITY_SLUG
    assert last_request(httpx_mock).url.path == "/api/communities/ror-data"


async def test_community_slug_is_url_quoted(client, httpx_mock):
    """Slugs are path segments; spaces and slashes must not break the route."""
    httpx_mock.add_response(json=envelope([], total=0))
    await client.communities.records("my community", page_size=1)
    path = last_request(httpx_mock).url.raw_path.decode().split("?", 1)[0]
    assert path == "/api/communities/my%20community/records"
    httpx_mock.add_response(json=envelope([], total=0))
    await client.communities.subcommunities("my community")
    path = last_request(httpx_mock).url.raw_path.decode().split("?", 1)[0]
    assert path == "/api/communities/my%20community/subcommunities"


async def test_community_records_sends_search_params(client, httpx_mock):
    httpx_mock.add_response(json=COMMUNITY_RECORDS_PAGE)
    page = await client.communities.records(
        COMMUNITY_SLUG, {"type": "dataset"}, query="ROR", page_size=5
    )
    assert page.total == COMMUNITY_RECORDS_PAGE["hits"]["total"]
    assert [item.id for item in page.results] == [RECORD_ID]
    assert last_params(httpx_mock) == {
        "type": "dataset",
        "q": "ROR",
        "size": "5",
        "page": "1",
    }
    assert last_request(httpx_mock).url.path == "/api/communities/ror-data/records"


async def test_base_url_override_points_elsewhere(httpx_mock, settings):
    httpx_mock.add_response(json=RECORD_PAYLOAD)
    async with ZenodoClient(
        settings=settings, base_url="https://example.org/api"
    ) as client:
        await client.records.get(RECORD_ID)
    assert last_request(httpx_mock).url.path == "/api/records/24378467"
    assert last_request(httpx_mock).url.host == "example.org"


async def test_rate_class_separates_the_search_routes(settings):
    """Only the two search routes allow 30 requests a minute without a token."""
    async with ZenodoClient(settings=settings) as client:
        for path in ("/api/records", "/api/communities/ror-data/records"):
            request = httpx.Request("GET", f"https://zenodo.org{path}")
            assert client._rate_class(request) == "search"
        for path in (
            "/api/records/24378467",
            "/api/records/24378467/versions",
            "/api/records/24378467/files",
            "/api/communities",
            "/api/communities/ror-data",
            "/api/communities/ror-data/subcommunities",
            "/api/vocabularies/resourcetypes",
            "/oai2d",
        ):
            request = httpx.Request("GET", f"https://zenodo.org{path}")
            assert client._rate_class(request) == "default"


async def test_rate_class_follows_the_base_url_path(settings):
    """Another InvenioRDM instance mounts its search routes below its own prefix."""
    async with ZenodoClient(
        settings=settings, base_url="https://example.org/rdm/api"
    ) as client:
        assert (
            client._rate_class(
                httpx.Request("GET", "https://example.org/rdm/api/records")
            )
            == "search"
        )
        assert (
            client._rate_class(httpx.Request("GET", "https://example.org/api/records"))
            == "default"
        )


async def test_mailto_kwarg_rides_user_agent(httpx_mock):
    httpx_mock.add_response(json=RECORD_PAYLOAD)
    settings = ZenodoSettings(
        _env_file=None, api_token=None, mailto=None, user_agent=None
    )
    async with ZenodoClient(settings=settings, mailto="kwarg@example.org") as client:
        await client.records.get(RECORD_ID)
    request = last_request(httpx_mock)
    assert "mailto:kwarg@example.org" in request.headers["user-agent"]


@pytest.mark.parametrize(
    "call",
    [
        pytest.param(
            lambda client: client.records.batch_get([str(RECORD_ID)]), id="records"
        ),
        pytest.param(
            lambda client: client.communities.batch_get([COMMUNITY_SLUG]),
            id="communities",
        ),
    ],
)
async def test_batch_get_is_rejected_without_a_request(client, httpx_mock, call):
    with pytest.raises(ConfigurationError, match=r"get\(\) per id"):
        await call(client)
    assert httpx_mock.get_requests() == []

"""Outgoing request shape: paths, params, paging guards, error mapping, 429."""

import pytest

from bibliofabric.exceptions import (
    APIError,
    ConfigurationError,
    NotFoundError,
    RateLimitError,
)
from bibliofabric.inspirehep import InspireHepClient

from ..conftest import envelope, literature_hit, load_fixture

LITERATURE = load_fixture("literature.json")
SEARCH_PAGE = load_fixture("literature_search.json")
CITATIONS = load_fixture("citations.json")
NOT_FOUND = load_fixture("notfound.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_get_sends_recid_path_and_accept_header(client, httpx_mock):
    httpx_mock.add_response(json=LITERATURE)
    record = await client.literature.get(451647)
    assert record.control_number == 451647
    request = last_request(httpx_mock)
    assert request.method == "GET"
    assert request.url.path == "/api/literature/451647"
    assert request.headers["accept"] == "application/json"


@pytest.mark.parametrize(
    "id", [451647, "451647", "https://inspirehep.net/api/literature/451647"]
)
async def test_get_accepts_id_spellings(client, httpx_mock, id):
    httpx_mock.add_response(json=LITERATURE)
    await client.literature.get(id)
    assert last_request(httpx_mock).url.path == "/api/literature/451647"


async def test_get_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    with pytest.raises(NotFoundError):
        await client.literature.get(999999999)


async def test_search_sends_q_sort_size_page(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE)
    await client.literature.search(
        query="hep-th", sort="mostcited", page=2, page_size=50
    )
    assert last_params(httpx_mock) == {
        "q": "hep-th",
        "sort": "mostcited",
        "size": "50",
        "page": "2",
    }


async def test_search_sends_filter_mapping(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.seminars.search(filters={"start_date": "upcoming"}, page_size=3)
    assert last_request(httpx_mock).url.path == "/api/seminars"
    params = last_params(httpx_mock)
    assert params["start_date"] == "upcoming"
    assert params["size"] == "3"


async def test_search_sends_select_as_fields(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.literature.search(
        query="recid:4328", select=["titles", "authors.full_name"]
    )
    assert last_params(httpx_mock)["fields"] == "titles,authors.full_name"


async def test_page_size_clamps_to_1000(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]))
    await client.literature.search(page_size=5000)
    assert last_params(httpx_mock)["size"] == "1000"


async def test_search_envelope_parses(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE)
    page = await client.literature.search(page_size=2)
    assert page.total == 198598
    assert len(page.results) == 2
    assert page.results[0].control_number is not None
    assert page.meta["links"]["next"].endswith("page=2")


async def test_iterate_pages_until_exhausted_without_duplicates(client, httpx_mock):
    first = [literature_hit(index) for index in (1, 2)]
    second = [literature_hit(3)]
    httpx_mock.add_response(json=envelope(first, total=3))
    httpx_mock.add_response(json=envelope(second, total=3))
    records = [record async for record in client.literature.iterate(page_size=2)]
    control_numbers = [record.control_number for record in records]
    assert sorted(control_numbers) == [1, 2, 3]
    assert len(set(control_numbers)) == 3
    assert last_params(httpx_mock)["page"] == "2"


async def test_iterate_respects_limit(client, httpx_mock):
    httpx_mock.add_response(
        json=envelope([literature_hit(1), literature_hit(2)], total=5)
    )
    records = [
        record async for record in client.literature.iterate(page_size=2, limit=1)
    ]
    assert len(records) == 1
    assert len(httpx_mock.get_requests()) == 1


@pytest.mark.parametrize("page,size,offset", [(1000, 1000, 999000), (101, 100, 10000)])
async def test_deep_paging_raises_without_request(
    client, httpx_mock, page, size, offset
):
    """A window past record 10000 would answer HTTP 400; guard before sending."""
    with pytest.raises(ConfigurationError, match="max_offset"):
        await client.literature.search(page=page, page_size=size)
    assert not httpx_mock.get_requests()


async def test_batch_get_ors_control_numbers(client, httpx_mock):
    hits = [literature_hit(4328), literature_hit(451647)]
    httpx_mock.add_response(json=envelope(hits))
    batch = await client.literature.batch_get(["4328", "451647"], field="id")
    assert set(batch) == {"4328", "451647"}
    assert (
        last_params(httpx_mock)["q"] == "control_number:4328 OR control_number:451647"
    )


async def test_by_doi_sends_identifier_route(client, httpx_mock):
    httpx_mock.add_response(json=LITERATURE)
    await client.literature.by_doi("10.1103/PhysRevLett.19.1264")
    assert last_request(httpx_mock).url.path == "/api/doi/10.1103/PhysRevLett.19.1264"


async def test_by_arxiv_sends_identifier_route(client, httpx_mock):
    httpx_mock.add_response(json=LITERATURE)
    await client.literature.by_arxiv("1207.7214")
    assert last_request(httpx_mock).url.path == "/api/arxiv/1207.7214"


async def test_by_orcid_sends_identifier_route(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("author.json"))
    await client.authors.by_orcid("0000-0002-9079-593X")
    assert last_request(httpx_mock).url.path == "/api/orcid/0000-0002-9079-593X"


@pytest.mark.parametrize("output_format", ["xml", "ris", ""])
async def test_formatted_rejects_unknown_format(client, httpx_mock, output_format):
    with pytest.raises(ConfigurationError, match="output_format"):
        await client.literature.formatted(451647, output_format=output_format)
    assert not httpx_mock.get_requests()


async def test_formatted_returns_text(client, httpx_mock):
    bibtex = load_fixture("bibtex.txt") if False else "@article{Maldacena:1997re}"
    httpx_mock.add_response(
        status_code=200, text=bibtex, headers={"content-type": "application/x-bibtex"}
    )
    text = await client.literature.formatted(451647, output_format="bibtex")
    assert text.startswith("@article")
    assert last_params(httpx_mock) == {"format": "bibtex"}


async def test_citations_reads_metadata_envelope(client, httpx_mock):
    httpx_mock.add_response(json=CITATIONS)
    page = await client.literature.citations(710805, page=1, page_size=2)
    assert page.total == 392
    assert len(page.results) == 2
    assert page.results[0].control_number is not None
    assert last_request(httpx_mock).url.path == "/api/literature/710805/citations"
    assert last_params(httpx_mock) == {"page": "1", "size": "2"}


async def test_iterate_citations_stops_at_limit(client, httpx_mock):
    httpx_mock.add_response(json=CITATIONS)
    summaries = [
        summary
        async for summary in client.literature.iterate_citations(710805, limit=1)
    ]
    assert len(summaries) == 1
    assert summaries[0].title is not None


async def test_rate_limit_429_maps_with_retry_after(client, httpx_mock):
    httpx_mock.add_response(
        status_code=429,
        json={"message": "too many requests"},
        headers={"Retry-After": "5"},
    )
    with pytest.raises(RateLimitError) as error:
        await client.literature.get(451647)
    assert error.value.retry_after == 5


async def test_size_above_1000_maps_api_error(client, httpx_mock):
    httpx_mock.add_response(
        json=load_fixture("error_size.json"),
        status_code=400,
    )
    with pytest.raises(APIError, match="1000"):
        await client.literature.get(451647, params={"size": "1001"})


async def test_mailto_kwarg_rides_user_agent(httpx_mock, settings):
    httpx_mock.add_response(json=LITERATURE)
    async with InspireHepClient(
        settings=settings, mailto="kwarg@example.org"
    ) as client:
        await client.literature.get(451647)
    request = httpx_mock.get_requests()[-1]
    assert "mailto:kwarg@example.org" in request.headers["user-agent"]

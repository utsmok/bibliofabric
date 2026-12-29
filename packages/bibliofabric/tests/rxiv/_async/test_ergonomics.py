"""Ergonomics regression tests: constructor shortcut and DOI forms."""

import pytest

from bibliofabric import NotFoundError
from bibliofabric.rxiv import RxivClient, RxivSettings

from ..conftest import envelope, load_fixture

DETAILS = load_fixture("details_doi.json")
WRONG_SERVER = load_fixture("details_doi_wrong_server_empty.json")
MEDRXIV_DOI = "10.1101/2020.09.09.20191205"
PUBS = load_fixture("pubs_doi.json")
PUBS_EMPTY = {"messages": [{"status": "no articles found"}], "collection": []}
PUBLISHED_DOI = "10.1371/journal.pone.0256482"
DOI = "10.1101/339747"

BASE = "https://api.biorxiv.org"


def user_agent(request) -> str:
    return request.headers["user-agent"]


def last_url(httpx_mock) -> str:
    return str(httpx_mock.get_requests()[-1].url)


async def test_mailto_reaches_the_user_agent(settings, httpx_mock):
    async with RxivClient(settings=settings, mailto="x@example.org") as client:
        httpx_mock.add_response(json=DETAILS)
        await client.details.by_doi(DOI)
        request = httpx_mock.get_requests()[-1]
        assert "x@example.org" in user_agent(request)


async def test_mailto_overrides_the_settings_value(httpx_mock):
    settings = RxivSettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
        mailto="settings@example.org",
    )
    async with RxivClient(settings=settings, mailto="x@example.org") as client:
        httpx_mock.add_response(json=DETAILS)
        await client.details.by_doi(DOI)
        request = httpx_mock.get_requests()[-1]
        assert "x@example.org" in user_agent(request)
        assert "settings@example.org" not in user_agent(request)


@pytest.mark.parametrize(
    ("doi", "expected"),
    [
        (DOI, f"{BASE}/details/biorxiv/{DOI}/na/json"),
        (
            f"https://doi.org/{DOI}",
            f"{BASE}/details/biorxiv/{DOI}/na/json",
        ),
        (
            f"https://www.biorxiv.org/content/{DOI}v1",
            f"{BASE}/details/biorxiv/{DOI}/na/json",
        ),
        (
            f"https://www.biorxiv.org/content/{DOI}v2.full",
            f"{BASE}/details/biorxiv/{DOI}/na/json",
        ),
        (
            f"https://biorxiv.org/content/{DOI}.abstract",
            f"{BASE}/details/biorxiv/{DOI}/na/json",
        ),
        (
            f"https://www.medrxiv.org/content/{DOI}v1",
            f"{BASE}/details/medrxiv/{DOI}/na/json",
        ),
    ],
)
async def test_details_by_doi_accepts_the_copied_doi_forms(
    client, httpx_mock, doi, expected
):
    httpx_mock.add_response(json=DETAILS)
    await client.details.by_doi(doi)
    assert last_url(httpx_mock) == expected


async def test_details_by_doi_explicit_server_wins(client, httpx_mock):
    httpx_mock.add_response(json=envelope([], cursor=0, count=0, total=0))
    with pytest.raises(NotFoundError):
        await client.details.by_doi(DOI, server="medrxiv")
    assert last_url(httpx_mock) == f"{BASE}/details/medrxiv/{DOI}/na/json"


async def test_details_by_doi_falls_back_to_the_other_server(client, httpx_mock):
    """The wrong server answers HTTP 200 with an empty collection."""
    medrxiv = load_fixture("details_doi_unpadded_date.json")
    medrxiv["collection"][0]["doi"] = MEDRXIV_DOI
    httpx_mock.add_response(json=WRONG_SERVER)
    httpx_mock.add_response(json=medrxiv)
    versions = await client.details.by_doi(MEDRXIV_DOI)
    assert versions[0].server == "medRxiv"
    assert [str(request.url) for request in httpx_mock.get_requests()] == [
        f"{BASE}/details/biorxiv/{MEDRXIV_DOI}/na/json",
        f"{BASE}/details/medrxiv/{MEDRXIV_DOI}/na/json",
    ]


async def test_details_by_doi_keeps_a_named_server_on_a_miss(client, httpx_mock):
    httpx_mock.add_response(json=WRONG_SERVER)
    with pytest.raises(NotFoundError):
        await client.details.by_doi(MEDRXIV_DOI, server="biorxiv")
    httpx_mock.add_response(json=WRONG_SERVER)
    with pytest.raises(NotFoundError):
        await client.details.by_doi(f"https://www.biorxiv.org/content/{MEDRXIV_DOI}v1")
    assert [str(request.url) for request in httpx_mock.get_requests()] == [
        f"{BASE}/details/biorxiv/{MEDRXIV_DOI}/na/json"
    ] * 2


async def test_details_by_doi_unknown_on_both_servers_raises(client, httpx_mock):
    httpx_mock.add_response(json=WRONG_SERVER)
    httpx_mock.add_response(json=WRONG_SERVER)
    with pytest.raises(NotFoundError, match="biorxiv or medrxiv"):
        await client.details.by_doi("10.1101/000000")
    assert len(httpx_mock.get_requests()) == 2


async def test_published_by_doi_falls_back_to_the_other_server(client, httpx_mock):
    """The ``pubs`` route answers the wrong server with an empty collection too."""
    httpx_mock.add_response(json=PUBS_EMPTY)
    httpx_mock.add_response(json=PUBS)
    links = await client.published.by_doi(PUBLISHED_DOI)
    assert links[0].preprint_platform == "medRxiv"
    assert [str(request.url) for request in httpx_mock.get_requests()] == [
        f"{BASE}/pubs/biorxiv/{PUBLISHED_DOI}/na/json",
        f"{BASE}/pubs/medrxiv/{PUBLISHED_DOI}/na/json",
    ]


async def test_published_by_doi_keeps_a_named_server_on_a_miss(client, httpx_mock):
    httpx_mock.add_response(json=PUBS_EMPTY)
    with pytest.raises(NotFoundError):
        await client.published.by_doi(PUBLISHED_DOI, server="biorxiv")
    httpx_mock.add_response(json=PUBS_EMPTY)
    with pytest.raises(NotFoundError):
        await client.published.by_doi(
            f"https://www.biorxiv.org/content/{MEDRXIV_DOI}v1"
        )
    assert [str(request.url) for request in httpx_mock.get_requests()] == [
        f"{BASE}/pubs/biorxiv/{PUBLISHED_DOI}/na/json",
        f"{BASE}/pubs/biorxiv/{MEDRXIV_DOI}/na/json",
    ]


async def test_published_by_doi_accepts_a_content_url(client, httpx_mock):
    httpx_mock.add_response(json=PUBS)
    await client.published.by_doi(f"https://www.medrxiv.org/content/{DOI}v1")
    assert last_url(httpx_mock) == f"{BASE}/pubs/medrxiv/{DOI}/na/json"


async def test_published_by_doi_unknown_doi_raises_not_found(client, httpx_mock):
    unrecognized = {
        "messages": [{"status": "DOI 10.1101/lm.054101.125 not recognizable"}],
        "collection": [],
    }
    httpx_mock.add_response(json=unrecognized)
    httpx_mock.add_response(json=unrecognized)
    with pytest.raises(NotFoundError, match="biorxiv or medrxiv"):
        await client.published.by_doi("10.1101/lm.054101.125")
    assert [str(request.url) for request in httpx_mock.get_requests()] == [
        f"{BASE}/pubs/biorxiv/10.1101/lm.054101.125/na/json",
        f"{BASE}/pubs/medrxiv/10.1101/lm.054101.125/na/json",
    ]

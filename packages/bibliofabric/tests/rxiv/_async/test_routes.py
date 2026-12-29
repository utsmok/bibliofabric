"""Request paths, cursor paging, status handling, and parsing per route."""

from datetime import date, datetime

import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError, ValidationError
from bibliofabric.rxiv import Preprint

from ..conftest import envelope, load_fixture

BASE = "https://api.biorxiv.org"


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_url(httpx_mock) -> str:
    return str(last_request(httpx_mock).url)


async def test_details_by_doi_returns_every_version(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("details_doi.json"))
    versions = await client.details.by_doi("https://doi.org/10.1101/339747")
    assert last_url(httpx_mock) == f"{BASE}/details/biorxiv/10.1101/339747/na/json"
    assert [version.version_number for version in versions] == [1, 2, 3, 4]
    assert versions[0].published_doi is None
    assert versions[0].author_list[0] == "Kvich, L. A."


async def test_details_by_doi_parses_an_unpadded_date(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("details_doi_unpadded_date.json"))
    versions = await client.details.by_doi(
        "10.64898/2026.11.20.768059", server="medrxiv"
    )
    assert (
        last_url(httpx_mock)
        == f"{BASE}/details/medrxiv/10.64898/2026.11.20.768059/na/json"
    )
    assert versions[0].date == date(2026, 8, 17)


async def test_details_by_doi_escapes_the_doi_in_the_path(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("details_doi.json"))
    await client.details.by_doi("10.1371/journal.pone(1)")
    assert (
        last_url(httpx_mock)
        == f"{BASE}/details/biorxiv/10.1371/journal.pone%281%29/na/json"
    )


async def test_details_by_doi_unknown_doi_raises(client, httpx_mock):
    httpx_mock.add_response(
        json={"messages": [{"status": "no posts found"}], "collection": []}
    )
    with pytest.raises(NotFoundError):
        await client.details.by_doi("10.1101/000000", server="medrxiv")


async def test_details_search_builds_range_cursor_and_category(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("details_interval.json"))
    page = await client.details.search(
        "2026-11-01",
        "2026-11-01",
        server="medrxiv",
        cursor=0,
        category="Cardiovascular Medicine",
    )
    assert last_url(httpx_mock) == (
        f"{BASE}/details/medrxiv/2026-11-01/2026-11-01/0"
        "?category=cardiovascular_medicine"
    )
    assert page.total == 43
    assert page.next_cursor == "30"
    assert page.results[0].server == "medRxiv"


async def test_details_search_accepts_dates_and_datetimes(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("details_interval.json"))
    page = await client.details.search(date(2026, 11, 1), date(2026, 11, 2))
    assert last_url(httpx_mock) == f"{BASE}/details/biorxiv/2026-11-01/2026-11-02/0"
    assert page.results
    httpx_mock.add_response(json=load_fixture("details_interval.json"))
    await client.details.search(
        datetime(2026, 11, 1, 23, 30), datetime(2026, 11, 2, 5, 0)
    )
    assert last_url(httpx_mock) == f"{BASE}/details/biorxiv/2026-11-01/2026-11-02/0"


async def test_details_search_accepts_the_cursor_string_of_a_page(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("details_interval.json"))
    await client.details.search("2026-11-01", "2026-11-02", cursor="30")
    assert last_url(httpx_mock) == f"{BASE}/details/biorxiv/2026-11-01/2026-11-02/30"


async def test_details_first_returns_the_first_version_or_none(client, httpx_mock):
    record = load_fixture("details_doi.json")["collection"][0]
    httpx_mock.add_response(
        url=f"{BASE}/details/biorxiv/2026-11-01/2026-11-02/0",
        json=envelope([record], cursor=0, count=1, total=1),
    )
    first = await client.details.first("2026-11-01", "2026-11-02")
    assert first is not None and first.doi == record["doi"]
    assert len(httpx_mock.get_requests()) == 1
    httpx_mock.add_response(
        url=f"{BASE}/details/biorxiv/2026-11-01/2026-11-02/0",
        json={"messages": [{"status": "no posts found"}], "collection": []},
    )
    assert await client.details.first("2026-11-01", "2026-11-02") is None


async def test_details_count_reports_the_total(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("details_interval.json"))
    assert await client.details.count("2026-11-01", "2026-11-02") == 43
    assert len(httpx_mock.get_requests()) == 1


async def test_details_iterate_follows_the_cursor(client, httpx_mock):
    record = load_fixture("details_doi.json")["collection"][0]
    for cursor, count in ((0, 30), (30, 30), (60, 1)):
        httpx_mock.add_response(
            url=f"{BASE}/details/biorxiv/2026-11-01/2026-11-02/{cursor}",
            json=envelope([record] * count, cursor=cursor, count=count, total=61),
        )
    records = [
        preprint
        async for preprint in client.details.iterate("2026-11-01", "2026-11-02")
    ]
    assert len(records) == 61


async def test_details_recent_returns_one_cursorless_page(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("details_interval.json"))
    page = await client.details.recent(days=2)
    assert last_url(httpx_mock) == f"{BASE}/details/biorxiv/2d"
    assert page.results
    assert page.next_cursor is None
    httpx_mock.add_response(json=load_fixture("details_interval.json"))
    page = await client.details.recent(posts=45)
    assert last_url(httpx_mock) == f"{BASE}/details/biorxiv/45"
    assert page.next_cursor is None


@pytest.mark.parametrize(
    ("posts", "days"),
    [(None, None), (5, 5), (True, None), (None, 0), (-3, None), (2.5, None)],
)
async def test_details_recent_rejects_bad_amounts(client, posts, days):
    with pytest.raises(ConfigurationError):
        await client.details.recent(posts=posts, days=days)


async def test_error_status_with_http_200_raises_api_error(client, httpx_mock):
    httpx_mock.add_response(
        json={
            "messages": [{"status": "Both dates must be in yyyy-mm-dd format"}],
            "collection": [],
        }
    )
    with pytest.raises(APIError) as error:
        await client.details.search("2026-11-01", "2026-11-02")
    assert error.value.response is not None
    assert error.value.response.status_code == 200
    assert error.value.request is not None


async def test_malformed_record_raises_validation_error(client, httpx_mock):
    record = load_fixture("details_doi.json")["collection"][0]
    record["funder"] = 12
    httpx_mock.add_response(
        json={
            "messages": [{"status": "ok", "cursor": 0, "count": 1}],
            "collection": [record],
        }
    )
    with pytest.raises(ValidationError) as error:
        await client.details.by_doi("10.1101/339747")
    assert error.value.response is not None
    assert error.value.response.status_code == 200
    assert error.value.request is not None


@pytest.mark.parametrize(
    ("args", "kwargs"),
    [
        (("2026/11/01", "2026-11-02"), {}),
        (("2026-11-03", "2026-11-02"), {}),
        (("2026-11-01", "2026-11-02"), {"cursor": -1}),
        (("2026-11-01", "2026-11-02"), {"cursor": "next"}),
        (("2026-02-31", "2026-11-02"), {}),
    ],
)
async def test_guards_reject_bad_arguments(client, args, kwargs):
    with pytest.raises(ConfigurationError):
        await client.details.search(*args, **kwargs)


async def test_blank_category_is_rejected_without_a_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="category"):
        await client.details.search("2026-11-01", "2026-11-02", category="   ")
    assert not httpx_mock.get_requests()


async def test_empty_ids_are_rejected_without_a_request(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.details.by_doi("   ")
    with pytest.raises(ConfigurationError):
        await client.published.by_doi("")
    with pytest.raises(ConfigurationError):
        await client.funders.search("  ", "2025-06-01", "2025-06-30")
    assert not httpx_mock.get_requests()


async def test_published_routes(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("pubs_doi.json"))
    links = await client.published.by_doi(
        "10.1371/journal.pone.0256482", server="medrxiv"
    )
    assert last_url(httpx_mock) == (
        f"{BASE}/pubs/medrxiv/10.1371/journal.pone.0256482/na/json"
    )
    assert links[0].preprint == "10.1101/2021.04.29.21256344"
    assert links[0].published_journal == "PLOS ONE"
    httpx_mock.add_response(json=load_fixture("pub.json"))
    page = await client.published.search_biorxiv("2026-11-01", "2026-11-02")
    assert last_url(httpx_mock) == f"{BASE}/pub/2026-11-01/2026-11-02/0"
    assert page.results[0].preprint == "10.64898/2026.03.19.712977"
    assert page.next_cursor is None
    httpx_mock.add_response(json=load_fixture("pub.json"))
    page = await client.published.search("2026-11-01", "2026-11-02")
    assert last_url(httpx_mock) == f"{BASE}/pubs/biorxiv/2026-11-01/2026-11-02/0"
    assert page.total == 3
    httpx_mock.add_response(
        json={"messages": [{"status": "no articles found"}], "collection": []}
    )
    page = await client.published.search_by_publisher(
        "10.15252", "2026-11-01", "2026-11-30"
    )
    assert last_url(httpx_mock) == f"{BASE}/publisher/10.15252/2026-11-01/2026-11-30/0"
    assert page.results == []
    with pytest.raises(ConfigurationError):
        await client.published.search_by_publisher(
            "10.15252/embj", "2026-11-01", "2026-11-30"
        )
    with pytest.raises(ConfigurationError):
        await client.published.search_by_publisher(
            "0.15252", "2026-11-01", "2026-11-30"
        )


async def test_published_first_and_count_use_one_request(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("pub.json"))
    first = await client.published.first("2026-11-01", "2026-11-02")
    assert first is not None and first.preprint == "10.64898/2026.03.19.712977"
    assert len(httpx_mock.get_requests()) == 1
    httpx_mock.add_response(json=load_fixture("pub.json"))
    assert await client.published.count("2026-11-01", "2026-11-02") == 3
    assert len(httpx_mock.get_requests()) == 2


async def test_published_by_doi_unknown_doi_raises(client, httpx_mock):
    empty = {"messages": [{"status": "no articles found"}], "collection": []}
    httpx_mock.add_response(json=empty)
    httpx_mock.add_response(json=empty)
    with pytest.raises(NotFoundError):
        await client.published.by_doi("10.1371/journal.pone.0000000")


async def test_published_recent_uses_the_cursorless_pub_forms(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("pub.json"))
    page = await client.published.recent(posts=25)
    assert last_url(httpx_mock) == f"{BASE}/pub/25"
    assert page.results
    assert page.next_cursor is None
    httpx_mock.add_response(json=load_fixture("pub.json"))
    page = await client.published.recent(days=7)
    assert last_url(httpx_mock) == f"{BASE}/pub/7d"
    assert page.next_cursor is None
    with pytest.raises(ConfigurationError):
        await client.published.recent(posts=5, days=5)


async def test_published_iterate_pages_through_the_cursor(client, httpx_mock):
    record = load_fixture("pub.json")["collection"][0]
    for cursor, count in ((0, 100), (100, 100), (200, 3)):
        httpx_mock.add_response(
            url=f"{BASE}/pubs/biorxiv/2026-11-01/2026-11-02/{cursor}",
            json=envelope([record] * count, cursor=cursor, count=count, total=203),
        )
    records = [
        article
        async for article in client.published.iterate("2026-11-01", "2026-11-02")
    ]
    assert len(records) == 203


async def test_published_iterate_biorxiv_uses_the_pub_route(client, httpx_mock):
    record = load_fixture("pub.json")["collection"][0]
    for cursor, count in ((0, 100), (100, 2)):
        httpx_mock.add_response(
            url=f"{BASE}/pub/2026-11-01/2026-11-02/{cursor}",
            json=envelope([record] * count, cursor=cursor, count=count, total=102),
        )
    records = [
        article
        async for article in client.published.iterate_biorxiv(
            "2026-11-01", "2026-11-02"
        )
    ]
    assert len(records) == 102
    assert str(httpx_mock.get_requests()[0].url).startswith(
        f"{BASE}/pub/2026-11-01/2026-11-02/0"
    )


async def test_published_iterate_by_publisher(client, httpx_mock):
    record = load_fixture("pub.json")["collection"][0]
    httpx_mock.add_response(
        url=f"{BASE}/publisher/10.15252/2026-11-01/2026-11-30/0",
        json=envelope([record] * 100, cursor=0, count=100, total=100),
    )
    records = [
        article
        async for article in client.published.iterate_by_publisher(
            "10.15252", "2026-11-01", "2026-11-30"
        )
    ]
    assert len(records) == 100


async def test_funder_route_takes_a_ror_id(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("funder.json"))
    page = await client.funders.search(
        "https://ror.org/00k4n6c32", "2025-06-01", "2025-06-30"
    )
    assert last_url(httpx_mock) == (
        f"{BASE}/funder/biorxiv/2025-06-01/2025-06-30/00k4n6c32/0"
    )
    funder = page.results[0].funder[0]
    assert funder.name == "European Commission"
    assert funder.id_type == "ROR"


async def test_funders_iterate_pages_through_the_cursor(client, httpx_mock):
    record = load_fixture("funder.json")["collection"][0]
    for cursor, count in ((0, 100), (100, 1)):
        httpx_mock.add_response(
            url=f"{BASE}/funder/biorxiv/2025-06-01/2025-06-30/00k4n6c32/{cursor}",
            json=envelope([record] * count, cursor=cursor, count=count, total=101),
        )
    records = [
        preprint
        async for preprint in client.funders.iterate(
            "00k4n6c32", "2025-06-01", "2025-06-30"
        )
    ]
    assert len(records) == 101


async def test_statistics_routes(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("sum.json"))
    content = await client.statistics.content("y")
    assert last_url(httpx_mock) == f"{BASE}/sum/y"
    assert content[0].year == 2013
    assert content[0].new_papers == 109
    httpx_mock.add_response(json=load_fixture("usage.json"))
    usage = await client.statistics.usage("medrxiv", "y")
    assert last_url(httpx_mock) == f"{BASE}/usage/y/medrxiv"
    assert usage[0].abstract_views == 3277367
    httpx_mock.add_response(json=load_fixture("sum.json"))
    monthly = await client.statistics.content("m")
    assert last_url(httpx_mock) == f"{BASE}/sum/m"
    assert monthly
    with pytest.raises(ConfigurationError):
        await client.statistics.content("d")


async def test_download_jats_fetches_the_url_of_a_preprint(client, httpx_mock):
    httpx_mock.add_response(text="<article>JATS</article>")
    preprint = Preprint(
        doi="10.1101/339747",
        version="1",
        jatsxml="https://www.biorxiv.org/content/early/2018/06/05/339747.source.xml",
    )
    text = await client.details.download_jats(preprint)
    assert text == "<article>JATS</article>"
    request = httpx_mock.get_requests()[0]
    assert (
        str(request.url)
        == "https://www.biorxiv.org/content/early/2018/06/05/339747.source.xml"
    )
    assert request.headers["Accept"] == "application/xml"


async def test_download_jats_resolves_a_doi_first(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("details_doi.json"))
    httpx_mock.add_response(text="<article/>")
    text = await client.details.download_jats("10.1101/339747")
    assert text == "<article/>"
    urls = [str(request.url) for request in httpx_mock.get_requests()]
    assert urls[0] == f"{BASE}/details/biorxiv/10.1101/339747/na/json"
    # Without a version the newest version answers.
    assert (
        urls[1] == "https://www.biorxiv.org/content/early/2019/05/10/339747.source.xml"
    )


async def test_download_jats_version_picks_one_version(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("details_doi.json"))
    httpx_mock.add_response(text="<article/>")
    await client.details.download_jats("10.1101/339747", version=1)
    assert (
        str(httpx_mock.get_requests()[1].url)
        == "https://www.biorxiv.org/content/early/2018/06/05/339747.source.xml"
    )


async def test_download_jats_unknown_version_raises(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("details_doi.json"))
    with pytest.raises(NotFoundError):
        await client.details.download_jats("10.1101/339747", version="9")
    assert len(httpx_mock.get_requests()) == 1


async def test_download_jats_without_a_url_raises(client, httpx_mock):
    preprint = Preprint(doi="10.1101/1", version="1", jatsxml="NA")
    with pytest.raises(ConfigurationError):
        await client.details.download_jats(preprint)
    assert httpx_mock.get_requests() == []


async def test_download_jats_follows_redirects(client, httpx_mock):
    httpx_mock.add_response(
        url="https://www.biorxiv.org/content/early/2019/05/10/339747.source.xml",
        status_code=301,
        headers={
            "Location": "https://www.biorxiv.org/content/biorxiv/early/"
            "2019/05/10/339747.source.xml"
        },
    )
    httpx_mock.add_response(
        url="https://www.biorxiv.org/content/biorxiv/early/2019/05/10/"
        "339747.source.xml",
        text="<article/>",
    )
    preprint = Preprint(
        doi="10.1101/339747",
        version="4",
        jatsxml="https://www.biorxiv.org/content/early/2019/05/10/339747.source.xml",
    )
    text = await client.details.download_jats(preprint)
    assert text == "<article/>"

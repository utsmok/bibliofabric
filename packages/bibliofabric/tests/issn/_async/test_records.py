"""Offline request-shape and paging tests for the records and LTWA routes."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.issn import LtwaEntry

from ..conftest import load_fixture

SEARCH_HTML = load_fixture("search_results.html")
LTWA_HTML = load_fixture("ltwa_rows.html")
LTWA_EMPTY_HTML = load_fixture("ltwa_page_empty.html")


def last_params(httpx_mock) -> list[tuple[str, str]]:
    return list(httpx_mock.get_requests()[-1].url.params.multi_items())


async def test_records_search_parses_hits(client, httpx_mock):
    httpx_mock.add_response(text=SEARCH_HTML)
    page = await client.records.search("0028-0836")
    assert page.total == 6
    assert [hit.issn for hit in page.results] == ["0028-0836", "1476-4687"]
    assert page.page == 1
    assert page.next_cursor is None
    assert page.meta["page_size"] == 20
    assert last_params(httpx_mock) == [
        ("search", "0028-0836"),
        ("page", "1"),
        ("page_size", "20"),
    ]


async def test_records_search_sends_form_filters(client, httpx_mock):
    httpx_mock.add_response(text=SEARCH_HTML)
    await client.records.search(
        "nature",
        fuzzy=True,
        chinese_script=True,
        partner_repositories=["kee", "roa"],
        iso_country=["GBR"],
        media=["ta", "cr"],
        category=["reg"],
        page=2,
        page_size=50,
        sort="title:desc",
    )
    assert last_params(httpx_mock) == [
        ("search", "nature"),
        ("fuzzy", "True"),
        ("chinese_script", "True"),
        ("partner_repositories", "kee"),
        ("partner_repositories", "roa"),
        ("iso_country", "GBR"),
        ("media", "ta"),
        ("media", "cr"),
        ("category", "reg"),
        ("sort_field", "title"),
        ("sort_order", "desc"),
        ("page", "2"),
        ("page_size", "50"),
    ]


async def test_records_search_sort_defaults_to_score(client, httpx_mock):
    httpx_mock.add_response(text=SEARCH_HTML)
    await client.records.search("nature")
    assert ("sort_field", "search score") not in last_params(httpx_mock)


async def test_records_search_rejects_unknown_partner_repository(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="partner_repositories"):
        await client.records.search("nature", partner_repositories=["nope"])
    assert not httpx_mock.get_requests()


@pytest.mark.parametrize(
    "kwargs",
    [
        pytest.param({}, id="no-arguments"),
        pytest.param({"sort": "title:desc", "fuzzy": True}, id="sort-flags-alone"),
    ],
)
async def test_records_search_requires_a_criterion(client, httpx_mock, kwargs):
    with pytest.raises(ConfigurationError, match="query or at least one filter"):
        await client.records.search(**kwargs)
    assert not httpx_mock.get_requests()


async def test_records_search_rejects_unknown_sort_values(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="sort accepts"):
        await client.records.search("nature", sort="date")
    with pytest.raises(ConfigurationError, match="order of sort accepts"):
        await client.records.search("nature", sort="title:up")
    with pytest.raises(ConfigurationError, match="one value"):
        await client.records.search("nature", sort=["title", "country"])
    assert not httpx_mock.get_requests()


@pytest.mark.parametrize("page_size", [0, 5, 19, 101])
async def test_records_search_rejects_page_sizes_outside_the_form(client, page_size):
    with pytest.raises(ConfigurationError, match="page_size must be"):
        await client.records.search("nature", page_size=page_size)


async def test_records_search_wraps_a_bare_string_filter(client, httpx_mock):
    httpx_mock.add_response(text=SEARCH_HTML)
    await client.records.search("nature", iso_country="GBR", category="reg")
    assert last_params(httpx_mock) == [
        ("search", "nature"),
        ("iso_country", "GBR"),
        ("category", "reg"),
        ("page", "1"),
        ("page_size", "20"),
    ]


async def test_records_first_costs_one_page(client, httpx_mock):
    httpx_mock.add_response(text=SEARCH_HTML)
    hit = await client.records.first("0028-0836")
    assert hit is not None and hit.issn == "0028-0836"
    assert last_params(httpx_mock)[1:] == [("page", "1"), ("page_size", "20")]
    assert len(httpx_mock.get_requests()) == 1


@pytest.mark.parametrize(
    "collect",
    [
        pytest.param(
            lambda client: client.records.iterate("nature", limit=0), id="records"
        ),
        pytest.param(lambda client: client.ltwa.iterate(limit=0), id="ltwa"),
    ],
)
async def test_iterate_limit_zero_sends_no_request(client, httpx_mock, collect):
    entries = [entry async for entry in collect(client)]
    assert entries == []
    assert not httpx_mock.get_requests()


async def test_records_iterate_rejects_negative_limit(client):
    with pytest.raises(ConfigurationError, match="non-negative"):
        client.records.iterate("nature", limit=-1)


async def test_records_count_reads_total(client, httpx_mock):
    httpx_mock.add_response(text=SEARCH_HTML)
    assert await client.records.count("0028-0836") == 6


async def test_records_count_raises_without_total(client, httpx_mock):
    """A search page without a ``data-hits`` total makes count() fail."""
    httpx_mock.add_response(text=SEARCH_HTML.replace('data-hits="6"', ""))
    with pytest.raises(ConfigurationError, match="cannot report a total"):
        await client.records.count("0028-0836")


async def test_records_iterate_stops_at_total(client, httpx_mock):
    httpx_mock.add_response(text=SEARCH_HTML)
    hits = [hit async for hit in client.records.iterate("nature", page_size=20)]
    # one page of the smallest served size reaches past the total of 6
    assert [hit.issn for hit in hits] == ["0028-0836", "1476-4687"]
    assert len(httpx_mock.get_requests()) == 1


async def test_records_iterate_stops_on_empty_page(client, httpx_mock):
    # synthesized from the real hits container: a page past the end has no
    # rows; the total of 400 keeps the total stop condition away
    first = SEARCH_HTML.replace('data-hits="6"', 'data-hits="400"')
    empty = '<html><body><div class="search-results__hits-items" data-hits="400"></div></body></html>'
    httpx_mock.add_response(text=first)
    httpx_mock.add_response(text=empty)
    hits = [hit async for hit in client.records.iterate("nature", page_size=20)]
    assert [hit.issn for hit in hits] == ["0028-0836", "1476-4687"]
    assert len(httpx_mock.get_requests()) == 2


@pytest.mark.parametrize(
    ("stub", "collect", "key", "expected"),
    [
        pytest.param(
            SEARCH_HTML,
            lambda client: client.records.iterate("nature", page_size=20, limit=1),
            lambda entry: entry.issn,
            ["0028-0836"],
            id="records",
        ),
        pytest.param(
            LTWA_HTML,
            lambda client: client.ltwa.iterate(page_size=20, limit=2),
            lambda entry: entry.word,
            ["Aabenraa", "Aachen"],
            id="ltwa",
        ),
    ],
)
async def test_iterate_limit_stops_collecting(
    client, httpx_mock, stub, collect, key, expected
):
    httpx_mock.add_response(text=stub)
    entries = [entry async for entry in collect(client)]
    assert [key(entry) for entry in entries] == expected


async def test_ltwa_search_parses_rows(client, httpx_mock):
    httpx_mock.add_response(text=LTWA_HTML)
    page = await client.ltwa.search(
        page=2, page_size=100, query="aachen", languages=["ger"]
    )
    assert page.page == 2
    assert page.total is None
    assert page.next_cursor is None
    assert page.meta["page_size"] == 100
    assert page.meta["sort"] == "word"
    assert page.meta["order"] == "asc"
    assert [entry.word for entry in page.results] == [
        "Aabenraa",
        "Aachen",
        "Aachener",
        "aakkos-",
    ]
    assert last_params(httpx_mock) == [
        ("page", "2"),
        ("page_size", "100"),
        ("order", "asc"),
        ("sort", "word"),
        ("search", "aachen"),
        ("languages", "ger"),
    ]


async def test_ltwa_search_sort_defaults_to_word_asc(client, httpx_mock):
    httpx_mock.add_response(text=LTWA_HTML)
    page = await client.ltwa.search(sort="abbreviation:desc")
    assert last_params(httpx_mock)[:4] == [
        ("page", "1"),
        ("page_size", "20"),
        ("order", "desc"),
        ("sort", "abbreviation"),
    ]
    assert page.meta["sort"] == "abbreviation"
    assert page.meta["order"] == "desc"


async def test_ltwa_search_rejects_page_below_one(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="page must be >= 1"):
        await client.ltwa.search(page=0)
    assert not httpx_mock.get_requests()


@pytest.mark.parametrize("page_size", [1, 5, 19, 101])
async def test_ltwa_rejects_page_sizes_outside_the_form(client, httpx_mock, page_size):
    with pytest.raises(ConfigurationError, match="page_size must be one of"):
        await client.ltwa.search(page_size=page_size)
    assert not httpx_mock.get_requests()


async def test_ltwa_rejects_unknown_sort_values(client):
    with pytest.raises(ConfigurationError, match="sort accepts"):
        await client.ltwa.search(sort="relevance")
    with pytest.raises(ConfigurationError, match="order of sort accepts"):
        await client.ltwa.search(sort="word:up")


async def test_ltwa_wraps_a_bare_languages_string(client, httpx_mock):
    httpx_mock.add_response(text=LTWA_HTML)
    page = await client.ltwa.search(query="aachen", languages="ger")
    assert last_params(httpx_mock) == [
        ("page", "1"),
        ("page_size", "20"),
        ("order", "asc"),
        ("sort", "word"),
        ("search", "aachen"),
        ("languages", "ger"),
    ]
    assert page.meta["page_size"] == 20


async def test_ltwa_first_costs_one_page(client, httpx_mock):
    httpx_mock.add_response(text=LTWA_HTML)
    entry = await client.ltwa.first(query="aachen")
    assert entry is not None and entry.word == "Aabenraa"
    assert last_params(httpx_mock)[:2] == [("page", "1"), ("page_size", "20")]
    assert len(httpx_mock.get_requests()) == 1


async def test_ltwa_iterate_rejects_negative_limit(client):
    with pytest.raises(ConfigurationError, match="non-negative"):
        client.ltwa.iterate(limit=-1)


async def test_ltwa_iterate_stops_on_empty_page(client, httpx_mock):
    httpx_mock.add_response(text=LTWA_HTML)
    httpx_mock.add_response(text=LTWA_EMPTY_HTML)
    entries = [entry async for entry in client.ltwa.iterate(page_size=20)]
    assert isinstance(entries[0], LtwaEntry)
    assert [entry.word for entry in entries] == [
        "Aabenraa",
        "Aachen",
        "Aachener",
        "aakkos-",
    ]
    assert len(httpx_mock.get_requests()) == 2

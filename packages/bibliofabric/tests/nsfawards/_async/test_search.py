"""Search behavior: query shape, filters, sorting, paging, error bodies."""

from datetime import date

import pytest

from bibliofabric import APIError, ConfigurationError
from bibliofabric.nsfawards import AwardFilters

from ..conftest import load_fixture

PAGE = load_fixture("awards_page.json")
EMPTY = load_fixture("awards_empty.json")
ERROR = load_fixture("awards_error.json")
FATAL = load_fixture("awards_fatal_error.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


async def test_search_returns_a_page(client, httpx_mock):
    httpx_mock.add_response(json=PAGE)
    page = await client.awards.search(query="water", page_size=3)
    assert page.total == 10000
    assert len(page.results) == 3
    award = page.results[0]
    assert award.id == "2624343"
    assert award.agency == "NSF"
    assert award.awardee_name == "Montana State University"
    assert award.start_date.year == 2027
    assert award.start_date.month == 9
    assert award.active_awd is True
    assert award.estimated_total_amt == 235639


async def test_search_sends_keyword_and_default_rpp(client, httpx_mock):
    httpx_mock.add_response(json=PAGE)
    await client.awards.search(query="water")
    params = last_request(httpx_mock).url.params
    assert params["keyword"] == "water"
    assert params["rpp"] == "25"
    assert params["offset"] == "0"


async def test_filters_serialize_to_the_wire_names(client, httpx_mock):
    httpx_mock.add_response(json=PAGE)
    await client.awards.search(
        filters=AwardFilters(
            awardee_state_code="VA",
            awardee_district_code=["VA01", "NY22"],
            date_start=date(2012, 12, 31),
            date_end=date(2013, 1, 15),
            estimated_total_amt_from=50000,
            active_awards=True,
            primary_program=["040106", "040107"],
        )
    )
    params = last_request(httpx_mock).url.params
    assert params["awardeeStateCode"] == "VA"
    assert params["awardeeDistrictCode"] == "VA01,NY22"
    assert params["dateStart"] == "12/31/2012"
    assert params["dateEnd"] == "01/15/2013"
    assert params["estimatedTotalAmtFrom"] == "50000"
    assert params["ActiveAwards"] == "true"
    assert params["primaryProgram"] == "040106,040107"


async def test_sort_maps_to_sortkey_and_strips_direction(client, httpx_mock):
    httpx_mock.add_response(json=PAGE)
    await client.awards.search(query="water", sort="awardTitle:desc")
    assert last_request(httpx_mock).url.params["sortKey"] == "awardTitle"


async def test_unknown_sort_field_raises(client):
    with pytest.raises(ConfigurationError, match="sortKey accepts"):
        await client.awards.search(query="water", sort="nope")


async def test_iterate_walks_offset_pages_without_duplicates(client, httpx_mock):
    first = load_fixture("awards_page.json")
    second = load_fixture("awards_empty.json")
    second["response"]["metadata"] = {"totalCount": 3, "rpp": 3, "offset": 3}
    httpx_mock.add_response(json=first)
    httpx_mock.add_response(json=second)
    awards = [award async for award in client.awards.iterate(page_size=3)]
    assert len(awards) == 3
    offsets = [request.url.params["offset"] for request in httpx_mock.get_requests()]
    assert offsets == ["0", "3"]


async def test_iterate_uses_the_default_iterate_page_size(client, httpx_mock):
    httpx_mock.add_response(json=PAGE)
    async for _ in client.awards.iterate(query="water"):
        break
    assert last_request(httpx_mock).url.params["rpp"] == "2500"


async def test_window_guard_rejects_offset_plus_rpp_over_10000(client):
    with pytest.raises(ConfigurationError, match="record window"):
        await client.awards.search(query="water", page=4, page_size=3000)


async def test_window_guard_allows_the_last_full_page(client, httpx_mock):
    httpx_mock.add_response(json=PAGE)
    await client.awards.search(query="water", page=4, page_size=2500)
    params = last_request(httpx_mock).url.params
    assert params["offset"] == "7500"


async def test_error_body_with_http_200_raises(client, httpx_mock):
    httpx_mock.add_response(json=ERROR, status_code=200)
    with pytest.raises(APIError, match="AwardAPI-002") as error:
        await client.awards.search(query="water")
    assert error.value.body == ERROR


async def test_fatal_error_body_raises(client, httpx_mock):
    httpx_mock.add_response(json=FATAL, status_code=200)
    with pytest.raises(APIError, match="AwardAPI-004"):
        await client.awards.count(query="water")


async def test_count_reads_totalcount(client, httpx_mock):
    httpx_mock.add_response(json=EMPTY)
    assert await client.awards.count(query="nothing matches") == 0
    assert last_request(httpx_mock).url.params["rpp"] == "1"


async def test_nested_journal_records_parse(client, httpx_mock):
    httpx_mock.add_response(json=PAGE)
    page = await client.awards.search(query="water", page_size=3)
    article = page.results[2].jrnl[0]
    assert article.article_title
    assert article.parent_publication_id

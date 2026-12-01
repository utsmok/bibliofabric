"""Outgoing request shape: paths, query parameters, paging, lookups."""

from datetime import datetime, timedelta, timezone

import pytest

from bibliofabric import ConfigurationError, NotFoundError
from bibliofabric.chemrxiv import (
    Author,
    ChemRxivClient,
    ChemRxivSettings,
    Item,
    ItemFilters,
)
from bibliofabric.chemrxiv.dialect import search_date

from ..conftest import BASE_URL, item, items_page, load_fixture

ITEM = load_fixture("item_by_id.json")
ITEM_PAGE = load_fixture("items_page.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_path(httpx_mock) -> str:
    """The request path as it went out, with the percent-encoding kept."""
    return last_request(httpx_mock).url.raw_path.decode().split("?", 1)[0]


def last_params(httpx_mock) -> dict[str, list[str]]:
    return params_of(last_request(httpx_mock))


def params_of(request) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = {}
    for key, value in request.url.params.multi_items():
        grouped.setdefault(key, []).append(value)
    return grouped


def all_params(httpx_mock) -> list[dict[str, list[str]]]:
    return [params_of(request) for request in httpx_mock.get_requests()]


async def test_search_sends_term_skip_and_limit(client, httpx_mock):
    httpx_mock.add_response(json=items_page([]))
    await client.items.search(query="water flow", page=2, page_size=25)
    request = last_request(httpx_mock)
    assert last_path(httpx_mock) == "/engage/chemrxiv/public-api/v1/items"
    assert last_params(httpx_mock) == {
        "term": ["water flow"],
        "skip": ["25"],
        "limit": ["25"],
    }
    assert request.headers["accept"] == "application/json"


async def test_search_clamps_page_size_to_50(client, httpx_mock):
    httpx_mock.add_response(json=items_page([]))
    await client.items.search(page_size=100)
    assert last_params(httpx_mock)["limit"] == ["50"]


async def test_search_maps_sort_token(client, httpx_mock):
    httpx_mock.add_response(json=items_page([]))
    await client.items.search(sort="published_date:desc")
    assert last_params(httpx_mock)["sort"] == ["PUBLISHED_DATE_DESC"]


async def test_search_accepts_the_wire_sort_token(client, httpx_mock):
    httpx_mock.add_response(json=items_page([]))
    await client.items.search(sort="VIEWS_COUNT_ASC")
    assert last_params(httpx_mock)["sort"] == ["VIEWS_COUNT_ASC"]


async def test_bad_sort_raises_without_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="sort"):
        await client.items.search(sort="title:desc")
    with pytest.raises(ConfigurationError, match="sort"):
        await client.items.search(sort="PUBLISHED_DATE_SIDEWAYS")
    assert not httpx_mock.get_requests()


async def test_filter_params_reach_the_query(client, httpx_mock):
    httpx_mock.add_response(json=items_page([]))
    filters = ItemFilters(
        author="Afouxenidis",
        search_date_from="2020-01-01",
        search_date_to="2020-12-31T23:59:59Z",
        search_license="5cc9d9bf7d4e0000ac04ef26",
        category_ids=["605c72ef153207001f6470cf"],
        subject_ids=["5e68cb1bd1f19d49ce3ac739"],
    )
    await client.items.search(filters=filters)
    assert last_params(httpx_mock) == {
        "skip": ["0"],
        "limit": ["10"],
        "author": ["Afouxenidis"],
        "searchDateFrom": ["2020-01-01"],
        "searchDateTo": ["2020-12-31T23:59:59Z"],
        "searchLicense": ["5cc9d9bf7d4e0000ac04ef26"],
        "categoryIds": ["605c72ef153207001f6470cf"],
        "subjectIds": ["5e68cb1bd1f19d49ce3ac739"],
    }


async def test_multi_value_ids_are_repeated(client, httpx_mock):
    httpx_mock.add_response(json=items_page([]))
    filters = ItemFilters(
        category_ids=[
            "605c72ef153207001f6470cf",
            "60adf37803f321001cb10567",
        ]
    )
    await client.items.search(filters=filters)
    assert last_params(httpx_mock)["categoryIds"] == [
        "605c72ef153207001f6470cf",
        "60adf37803f321001cb10567",
    ]


async def test_bad_category_id_raises_without_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="24-character hexadecimal"):
        await client.items.search(filters=ItemFilters(category_ids=["short"]))
    assert not httpx_mock.get_requests()


async def test_iterate_walks_the_skip_offset(client, httpx_mock):
    first = items_page([item(f"{i:024x}") for i in range(3)], total=5)
    second = items_page([item("a" * 24), item("b" * 24)], total=5)
    httpx_mock.add_response(json=first)
    httpx_mock.add_response(json=second)
    collected = [record async for record in client.items.iterate(page_size=3)]
    assert len(collected) == 5
    skips = [params["skip"][0] for params in all_params(httpx_mock) if "skip" in params]
    assert skips == ["0", "3"]


async def test_get_reads_the_item_route(client, httpx_mock):
    httpx_mock.add_response(json=ITEM)
    record = await client.items.get(ITEM["id"])
    assert record.id == ITEM["id"]
    assert last_path(httpx_mock) == f"/engage/chemrxiv/public-api/v1/items/{ITEM['id']}"


async def test_missing_item_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(status_code=404)
    with pytest.raises(NotFoundError):
        await client.items.get("0" * 24)


async def test_withdrawn_item_answers_410(client, httpx_mock):
    httpx_mock.add_response(status_code=410)
    with pytest.raises(NotFoundError, match="withdrawn"):
        await client.items.get("0" * 24)


async def test_by_doi_keeps_the_prefix_slash(client, httpx_mock):
    httpx_mock.add_response(json=ITEM)
    record = await client.items.by_doi("https://doi.org/10.26434/chemrxiv-2024-25hj6")
    assert record.doi == ITEM["doi"]
    assert last_path(httpx_mock) == (
        "/engage/chemrxiv/public-api/v1/items/doi/10.26434/chemrxiv-2024-25hj6"
    )


async def test_by_doi_with_version_suffix(client, httpx_mock):
    httpx_mock.add_response(json=ITEM)
    await client.items.by_doi("10.26434/chemrxiv.8011268.v1")
    assert last_path(httpx_mock).endswith("/items/doi/10.26434/chemrxiv.8011268.v1")


async def test_listing_routes_send_no_paging_params(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("categories.json"))
    httpx_mock.add_response(json=load_fixture("subjects.json"))
    httpx_mock.add_response(json=load_fixture("licenses.json"))
    await client.categories.search()
    await client.subjects.search()
    await client.licenses.search()
    for request in httpx_mock.get_requests():
        assert request.url.params.multi_items() == []
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == [
        "/engage/chemrxiv/public-api/v1/categories",
        "/engage/chemrxiv/public-api/v1/subjects",
        "/engage/chemrxiv/public-api/v1/licenses",
    ]


async def test_first_on_an_unpaged_list_sends_no_paging_params(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("categories.json"))
    category = await client.categories.first()
    assert category is not None
    assert last_path(httpx_mock) == "/engage/chemrxiv/public-api/v1/categories"
    assert last_request(httpx_mock).url.params.multi_items() == []


async def test_count_requests_one_record(client, httpx_mock):
    httpx_mock.add_response(json=items_page([], total=23017))
    assert await client.items.count() == 23017
    assert last_params(httpx_mock) == {"skip": ["0"], "limit": ["1"]}


async def test_api_version_reads_the_version_route(client, httpx_mock):
    httpx_mock.add_response(json={"version": "0.0.112"})
    assert await client.api_version() == "0.0.112"
    assert last_path(httpx_mock) == "/engage/chemrxiv/public-api/v1/version"


async def test_oai_endpoint_mounts_on_the_api_host(client):
    assert client.oai._endpoint == f"{BASE_URL}/oai"


async def test_batch_get_is_unsupported(client):
    with pytest.raises(ConfigurationError):
        await client.items.batch_get(["0" * 24, "1" * 24])


async def test_by_doi_410_raises_not_found_and_bad_doi_raises_config_error(
    client, httpx_mock
):
    with pytest.raises(ConfigurationError):
        await client.items.by_doi("   ")
    httpx_mock.add_response(status_code=410)
    with pytest.raises(NotFoundError, match="withdrawn"):
        await client.items.by_doi("10.26434/chemrxiv-2024-25hj6")


async def test_taxonomy_resources_disable_get_and_exists(client):
    for resource in (client.categories, client.subjects, client.licenses):
        with pytest.raises(ConfigurationError):
            await resource.get("abc")
        with pytest.raises(ConfigurationError):
            await resource.exists("abc")


def test_search_date_converts_aware_datetime_to_utc():
    dt = datetime(2024, 6, 1, 14, 30, 0, tzinfo=timezone(timedelta(hours=2)))
    assert search_date(dt) == "2024-06-01T12:30:00Z"


def test_item_and_common_models_accept_null_lists():
    item = Item.model_validate(
        {
            "id": "1",
            "categories": None,
            "funders": None,
            "authors": None,
            "keywords": None,
        }
    )
    assert item.categories == []
    assert item.authors == []
    author = Author.model_validate({"firstName": "A", "institutions": None})
    assert author.institutions == []


async def test_settings_base_url_override():
    s = ChemRxivSettings(_env_file=None, base_url="https://engage.example.org/api/v1")
    async with ChemRxivClient(settings=s) as c:
        assert c.base_url == "https://engage.example.org/api/v1"

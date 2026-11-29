"""Client-side guards that mirror Crossref's 400 responses, and error messages."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.crossref import FunderFilters, MemberFilters
from bibliofabric.crossref._async.works import WorksResource

from .conftest import works_envelope


@pytest.mark.parametrize(
    "sort", ["issued", "published", "published-print", "published-online"]
)
async def test_cursor_iteration_rejects_date_sorts(client, sort):
    with pytest.raises(ConfigurationError, match="Cursor iteration"):
        [item async for item in client.works.iterate(sort=sort)]


@pytest.mark.parametrize("sort", ["issued:desc", "published:asc"])
async def test_cursor_date_sort_error_names_the_sort(client, sort):
    with pytest.raises(ConfigurationError, match=sort.split(":")[0]):
        [item async for item in client.works.iterate(sort=sort)]


async def test_cursor_iteration_allows_citation_sort(httpx_mock, client):
    httpx_mock.add_response(json=works_envelope([]))
    items = [
        item async for item in client.works.iterate(sort="is-referenced-by-count:desc")
    ]
    assert items == []
    params = httpx_mock.get_requests()[0].url.params
    assert params["sort"] == "is-referenced-by-count"
    assert params["cursor"] == "*"


async def test_journals_reject_sort_and_select(httpx_mock, client):
    with pytest.raises(ConfigurationError, match="does not support sorting"):
        await client.journals.search(sort="score")
    with pytest.raises(ConfigurationError, match="does not support field selection"):
        await client.journals.search(select=["title"])
    with pytest.raises(ConfigurationError, match="does not support field selection"):
        await client.journals.get("2049-3630", select=["title"])
    assert httpx_mock.get_requests() == []


async def test_types_reject_query_and_filter(httpx_mock, client):
    with pytest.raises(ConfigurationError, match="does not support free-text query"):
        await client.types.search(query="journal")
    with pytest.raises(
        ConfigurationError, match="/types route does not support filter"
    ):
        await client.types.search({"type": "journal-article"})
    with pytest.raises(ConfigurationError, match="does not support page/offset paging"):
        await client.types.search(page=1)
    with pytest.raises(ConfigurationError, match="does not support sorting"):
        await client.types.search(sort="id")
    with pytest.raises(ConfigurationError, match="does not support field selection"):
        await client.types.search(select=["id"])
    assert httpx_mock.get_requests() == []


async def test_funders_reject_sort(httpx_mock, client):
    with pytest.raises(ConfigurationError, match="does not support sorting"):
        await client.funders.search(FunderFilters(location="Netherlands"), sort="score")


async def test_members_accept_their_own_filters(httpx_mock, client):
    httpx_mock.add_response(
        json={"status": "ok", "message": {"items": [], "total-results": 0}}
    )
    await client.members.search(MemberFilters(prefix="10.1038"))
    assert httpx_mock.get_requests()[0].url.params["filter"] == "prefix:10.1038"


async def test_prefixes_has_no_list_route(client):
    for call in (client.prefixes.search, client.prefixes.count):
        with pytest.raises(
            ConfigurationError, match=r"Use get\(prefix\) or works\(prefix\) instead"
        ):
            await call()
    with pytest.raises(
        ConfigurationError, match=r"Use get\(prefix\) or works\(prefix\) instead"
    ):
        [item async for item in client.prefixes.iterate()]


async def test_batch_get_is_disabled_outside_works(httpx_mock, client):
    # Crossref has no ``id`` filter on these routes and answers 400, so the
    # call must fail before any request goes out. Prefixes and licenses have
    # no id route at all, so their stubs name the list methods instead.
    for call in (
        client.journals.batch_get,
        client.funders.batch_get,
        client.members.batch_get,
        client.types.batch_get,
    ):
        with pytest.raises(ConfigurationError, match="batch_get is disabled"):
            await call(["1932-6203"])
    for call in (client.prefixes.batch_get, client.licenses.batch_get):
        with pytest.raises(ConfigurationError, match=r"does not support batch_get\(\)"):
            await call(["1932-6203"])
    assert httpx_mock.get_requests() == []


async def test_search_with_cursor_also_rejects_date_sorts(httpx_mock, client):
    with pytest.raises(ConfigurationError, match="published"):
        await client.works.search(cursor="*", sort="published:desc")
    assert httpx_mock.get_requests() == []


@pytest.mark.parametrize("sort", ["score:invalid", "score:", ":desc"])
async def test_invalid_sort_order_or_empty_field_is_rejected(httpx_mock, client, sort):
    with pytest.raises(ConfigurationError):
        await client.works.search(sort=sort)
    assert httpx_mock.get_requests() == []


@pytest.mark.parametrize("page", [0, -1])
async def test_non_positive_page_is_rejected(httpx_mock, client, page):
    with pytest.raises(ConfigurationError, match="page must be >= 1"):
        await client.works.search(page=page)
    assert httpx_mock.get_requests() == []


@pytest.mark.parametrize(
    "resource_name", ["journals", "funders", "members", "types", "licenses"]
)
async def test_non_works_routes_reject_cursor(httpx_mock, client, resource_name):
    resource = getattr(client, resource_name)
    with pytest.raises(ConfigurationError, match="does not support cursor"):
        await resource.search(cursor="*")
    with pytest.raises(ConfigurationError, match="does not support cursor"):
        [item async for item in resource.iterate(cursor="*")]
    assert httpx_mock.get_requests() == []


async def test_licenses_has_no_single_item_route(httpx_mock, client):
    with pytest.raises(ConfigurationError, match=r"Use search\(\) or iterate\(\)"):
        await client.licenses.get("https://creativecommons.org/licenses/by/4.0/")
    with pytest.raises(ConfigurationError, match=r"Use search\(\) or iterate\(\)"):
        await client.licenses.exists("https://creativecommons.org/licenses/by/4.0/")
    assert httpx_mock.get_requests() == []


async def test_scoped_works_refuses_single_work_methods(client):
    scope = client.journals.works("2049-3630")
    assert isinstance(client.works, WorksResource)
    assert isinstance(scope, WorksResource)
    # CR-4: repeated calls with the same arguments return the same object.
    assert scope is client.journals.works("2049-3630")
    assert (
        client.funders.works("10.13039/100000001", include_descendants=True)
        is not scope
    )
    assert scope is not client.works
    for name in ("get", "exists", "agency", "latest_version"):
        assert hasattr(client.works, name)
        with pytest.raises(ConfigurationError, match="single works only"):
            await getattr(scope, name)("10.1234/x")

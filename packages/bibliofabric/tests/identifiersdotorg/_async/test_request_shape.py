"""Outgoing request shapes of the registry resources."""

import pytest

from bibliofabric.exceptions import ConfigurationError, NotFoundError

from ..conftest import REGISTRY_BASE_URL, hal_page, load_fixture


async def test_namespace_by_prefix_request(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("namespace_single.json"))
    namespace = await client.namespaces.by_prefix("taxonomy")
    assert namespace.mir_id == "MIR:00000006"
    request = httpx_mock.get_requests()[0]
    assert str(request.url) == (
        f"{REGISTRY_BASE_URL}/restApi/namespaces/search/findByPrefix?prefix=taxonomy"
    )


async def test_namespace_by_prefix_missing_raises(client, httpx_mock):
    httpx_mock.add_response(status_code=404, json=load_fixture("not_found.json"))
    with pytest.raises(NotFoundError):
        await client.namespaces.by_prefix("zzznotaprefix")


async def test_namespace_get_by_numeric_id(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("namespace_single.json"))
    namespace = await client.namespaces.get(28)
    assert namespace.prefix == "taxonomy"
    assert (
        str(httpx_mock.get_requests()[0].url)
        == f"{REGISTRY_BASE_URL}/restApi/namespaces/28"
    )


async def test_namespace_search_sends_paging_and_spring_sort(client, httpx_mock):
    httpx_mock.add_response(json=hal_page("namespaces", [], total=0))
    page = await client.namespaces.search(page=1, page_size=5, sort="name:asc")
    assert page.total == 0
    url = str(httpx_mock.get_requests()[0].url)
    assert "page=1" in url and "size=5" in url and "sort=name%2Casc" in url


async def test_namespace_search_sort_rejects_sequences(client):
    with pytest.raises(ConfigurationError):
        await client.namespaces.search(sort=["name:asc", "id:desc"])


async def test_by_prefix_start_walks_to_the_last_page(client, httpx_mock):
    httpx_mock.add_response(
        json=hal_page(
            "namespaces",
            load_fixture("namespace_page.json")["_embedded"]["namespaces"],
            total=869,
            page=0,
        )
    )
    # One full page (2 records) below the reported total triggers page 2.
    httpx_mock.add_response(json=hal_page("namespaces", [], total=869, page=1))
    namespaces = await client.namespaces.by_prefix_start("tax")
    assert [n.prefix for n in namespaces] == ["genedb", "refseq.gcf"]
    requests = httpx_mock.get_requests()
    first, second = str(requests[0].url), str(requests[-1].url)
    assert "prefixStart=tax" in first and "size=1000" in first and "page=0" in first
    assert "page=1" in second


async def test_by_prefix_containing_sends_the_content_param(client, httpx_mock):
    httpx_mock.add_response(json=hal_page("namespaces", [], total=0))
    prefixes = await client.namespaces.by_prefix_containing("onomy")
    assert prefixes == []
    assert "content=onomy" in str(httpx_mock.get_requests()[0].url)


async def test_resource_search_routes(client, httpx_mock):
    httpx_mock.add_response(
        json=hal_page(
            "resources",
            load_fixture("resource_page.json")["_embedded"]["resources"],
        )
    )
    records = await client.resources.by_namespace(28)
    assert len(records) == 2
    assert "id=28" in str(httpx_mock.get_requests()[0].url)

    httpx_mock.add_response(json=hal_page("resources", [], total=0))
    assert await client.resources.by_provider_code("ols") == []
    assert "providerCode=ols" in str(httpx_mock.get_requests()[-1].url)

    httpx_mock.add_response(json=hal_page("resources", [], total=0))
    records = await client.resources.by_namespace_and_provider_code(28, "ols")
    assert records == []
    assert "namespaceId=28" in str(httpx_mock.get_requests()[-1].url)
    assert "providerCode=ols" in str(httpx_mock.get_requests()[-1].url)


async def test_resource_batch_get_is_disabled(client):
    with pytest.raises(ConfigurationError):
        await client.resources.batch_get(["3", "4"])


async def test_institution_routes(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("institution_single.json"))
    institution = await client.institutions.by_name("European Bioinformatics Institute")
    assert institution.id == 2
    assert "findByName?name=" in str(httpx_mock.get_requests()[0].url)

    httpx_mock.add_response(json=hal_page("institutions", [], total=0))
    assert await client.institutions.by_name_fragment("EMBL") == []
    assert "nameContent=EMBL" in str(httpx_mock.get_requests()[-1].url)

    httpx_mock.add_response(json=hal_page("institutions", [], total=0))
    assert await client.institutions.by_country_code("GB") == []
    assert "countryCode=GB" in str(httpx_mock.get_requests()[-1].url)


async def test_location_get_uses_the_country_code_as_id(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("location_single.json"))
    location = await client.locations.get("GB")
    assert location.country_name == "United Kingdom"
    assert (
        str(httpx_mock.get_requests()[0].url)
        == f"{REGISTRY_BASE_URL}/restApi/locations/GB"
    )


async def test_usage_route(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("namespace_usage.json"))
    usage = await client.namespace_usage("4dn")
    assert usage.nb_uniq_visitors == 127
    assert usage.nb_visits == 133
    assert str(httpx_mock.get_requests()[0].url).endswith("/statistics/namespace/4dn")


async def test_unpaged_full_page_walk_stops_after_one_request(client, httpx_mock):
    """An unpaged answer that fills one page must end the walk.

    The unpaged registry routes ignore ``page`` and ``size``; asking again
    returns the identical body, so an unpaged answer of 1000 records (the
    full page size) used to loop forever.
    """
    body = {
        "_embedded": {
            "resources": [{"id": i, "providerCode": ""} for i in range(1000)]
        },
        "_links": {},
    }
    httpx_mock.add_response(json=body)
    records = await client.resources.by_namespace(28)
    assert len(records) == 1000
    assert len(httpx_mock.get_requests()) == 1

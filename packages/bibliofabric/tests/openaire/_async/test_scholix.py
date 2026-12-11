"""Scholix routing: V3 by default, V2 for link_provider, date-filter fail-fast."""

import pytest

from bibliofabric import ConfigurationError, ValidationError
from bibliofabric.openaire import ScholixFilters

from .conftest import json_response, load, params_of


async def test_search_defaults_to_v3(httpx_mock, client):
    httpx_mock.add_response(**json_response(load("scholix_page.json")))
    page = await client.scholix.search(None, page_size=25)
    request = httpx_mock.get_request()
    assert request.url.host == "scholix.test"
    assert request.url.path == "/v3/Links"
    params = params_of(request)
    assert params["page"] == "0"
    assert params["size"] == "25"
    assert page.total == 116
    assert page.results[0].relationship_type.name == "IsRelatedTo"


async def test_date_filters_raise_configuration_error(httpx_mock, client):
    for bad_filter in (
        ScholixFilters(source_pid="10.1234/x", from_date="2020-01-01"),
        ScholixFilters(target_pid="10.1234/y", to_date="2021"),
        {"sourcePid": "10.1234/x", "from": "2020-01-01"},
        {"sourcePid": "10.1234/x", "to": "2021"},
        {"sourcePid": "10.1234/x", "from_date": "2020-01-01"},
        {"sourcePid": "10.1234/x", "to_date": "2021"},
    ):
        with pytest.raises(ConfigurationError, match="from_date"):
            await client.scholix.search(bad_filter)
        with pytest.raises(ConfigurationError, match="from_date"):
            client.scholix.iterate(bad_filter)
    assert httpx_mock.get_requests() == []


async def test_link_provider_routes_to_v2(httpx_mock, client):
    httpx_mock.add_response(**json_response(load("scholix_page.json")))
    await client.scholix.search(
        ScholixFilters(source_pid="10.1234/x", link_provider="Crossref")
    )
    request = httpx_mock.get_request()
    assert request.url.path == "/v2/Links"
    assert params_of(request)["linkProvider"] == "Crossref"


async def test_dict_filters_supported_on_scholix(httpx_mock, client):
    httpx_mock.add_response(**json_response(load("scholix_page.json")))
    await client.scholix.search(
        {"sourcePid": "10.1234/x", "linkProvider": "OpenCitations"}
    )
    request = httpx_mock.get_request()
    assert request.url.path == "/v2/Links"
    assert params_of(request)["linkProvider"] == "OpenCitations"


async def test_doi_pids_normalized_before_send(httpx_mock, client):
    bare = "10.5281/zenodo.3509134"
    cases = [
        (
            ScholixFilters(source_pid="https://doi.org/10.5281/zenodo.3509134"),
            "sourcePid",
            "/v3/Links",
        ),
        (
            ScholixFilters(source_pid="doi:10.5281/ZENODO.3509134"),
            "sourcePid",
            "/v3/Links",
        ),
        (
            ScholixFilters(target_pid="https://doi.org/10.5281/zenodo.3509134"),
            "targetPid",
            "/v3/Links",
        ),
        (
            ScholixFilters(target_pid="doi:10.5281/zenodo.3509134"),
            "targetPid",
            "/v3/Links",
        ),
        ({"sourcePid": "doi:10.5281/zenodo.3509134"}, "sourcePid", "/v3/Links"),
        ({"targetPid": "doi:10.5281/zenodo.3509134"}, "targetPid", "/v3/Links"),
        (
            ScholixFilters(
                source_pid="https://doi.org/10.5281/zenodo.3509134",
                link_provider="Crossref",
            ),
            "sourcePid",
            "/v2/Links",
        ),
    ]
    for filters, _key, _path in cases:
        httpx_mock.add_response(**json_response(load("scholix_page.json")))
        await client.scholix.search(filters)
    requests = httpx_mock.get_requests()
    assert len(requests) == len(cases)
    for (_filters, key, path), request in zip(cases, requests, strict=True):
        assert request.url.path == path
        assert params_of(request)[key] == bare


async def test_non_doi_pids_pass_through(httpx_mock, client):
    pids = ("35652342", "21.15109/DESC0002906")
    for pid in pids:
        httpx_mock.add_response(**json_response(load("scholix_page.json")))
        await client.scholix.search(ScholixFilters(source_pid=pid))
    requests = httpx_mock.get_requests()
    assert len(requests) == len(pids)
    for pid, request in zip(pids, requests, strict=True):
        assert params_of(request)["sourcePid"] == pid


async def test_links_and_scholix_fail_fast_on_unsupported_core_params(
    httpx_mock, client
):
    with pytest.raises(ConfigurationError, match="query_param is None"):
        await client.research_products._links.search(query="quantum")
    with pytest.raises(ConfigurationError, match="sort_param is None"):
        await client.research_products._links.search(sort="date")
    with pytest.raises(ConfigurationError, match="select_param is None"):
        await client.scholix._v3.search(select=["Source"])
    with pytest.raises(
        ConfigurationError, match="cursor_param and dialect.cursor_header are both None"
    ):
        await client.scholix._v3.search(cursor="*")
    assert httpx_mock.get_requests() == []


async def test_list_link_providers(httpx_mock, client):
    httpx_mock.add_response(**json_response(load("scholix_providers.json")))
    providers = await client.scholix.list_link_providers()
    request = httpx_mock.get_request()
    assert request.url.path == "/v2/LinkProvider"
    assert providers and providers[0].name == "Crossref"
    assert providers[0].total_relationships == 1200000


async def test_list_link_publishers_in_target_and_in_source(httpx_mock, client):
    httpx_mock.add_response(
        **json_response([{"name": "Elsevier", "totalRelationships": 99}])
    )
    httpx_mock.add_response(**json_response([]))
    publishers = await client.scholix.list_link_publishers(name="Elsevier")
    in_source = await client.scholix.list_link_publishers(in_target=False)
    reqs = httpx_mock.get_requests()
    assert reqs[0].url.path == "/v2/LinkPublisher/inTarget"
    assert params_of(reqs[0])["name"] == "Elsevier"
    assert publishers[0].name == "Elsevier"
    assert publishers[0].total_relationships == 99
    assert reqs[1].url.path == "/v2/LinkPublisher/inSource"
    assert in_source == []


async def test_list_link_providers_and_publishers_wrap_validation_error(
    httpx_mock, client
):
    httpx_mock.add_response(**json_response([{"totalRelationships": "not-an-int"}]))
    with pytest.raises(ValidationError):
        await client.scholix.list_link_providers()

    httpx_mock.add_response(**json_response([{"totalRelationships": "not-an-int"}]))
    with pytest.raises(ValidationError):
        await client.scholix.list_link_publishers()


async def test_kpi_document(httpx_mock, client):
    httpx_mock.add_response(**json_response({"links": 1}))
    kpi = await client.scholix.kpi()
    assert httpx_mock.get_request().url.path == "/kpi/getKPI"
    assert '"links"' in kpi


async def test_snake_case_dict_filters_map_to_wire_names(httpx_mock, client):
    httpx_mock.add_response(**json_response(load("scholix_page.json")))
    await client.scholix.search(
        {"source_pid": "https://doi.org/10.1234/x", "link_provider": "DataCite"}
    )
    request = httpx_mock.get_request()
    assert request.url.path == "/v2/Links"
    params = params_of(request)
    assert params["linkProvider"] == "DataCite"
    assert params["sourcePid"] == "10.1234/x"
    assert "link_provider" not in params
    assert "source_pid" not in params


async def test_list_pid_values_normalize_each_element_and_repeat(httpx_mock, client):
    httpx_mock.add_response(**json_response(load("scholix_page.json")))
    await client.scholix.search(
        {"targetPid": ["https://doi.org/10.1234/a", "doi:10.5678/b"]}
    )
    request = httpx_mock.get_request()
    assert request.url.path == "/v3/Links"
    assert request.url.params.get_list("targetPid") == ["10.1234/a", "10.5678/b"]


async def test_unknown_scholix_filter_keys_pass_through(httpx_mock, client):
    filters = ScholixFilters.model_validate({"new_upstream_param": "x"})
    httpx_mock.add_response(**json_response(load("scholix_page.json")))
    await client.scholix.search(filters)
    assert params_of(httpx_mock.get_request())["new_upstream_param"] == "x"

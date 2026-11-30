"""Outgoing request shape: the POST body, criteria nesting, paging, guards."""

import json

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.nihreporter import (
    AdvancedTextSearch,
    NameCriteria,
    NihReporterSettings,
    ProjectFilters,
    StudySectionCriteria,
)

from ..conftest import load_fixture

PROJECT_PAGE = load_fixture("project.json")
PUB_PAGE = load_fixture("publication_page.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def request_body(request):
    """The JSON body of an outgoing request (httpx requests carry raw bytes)."""
    return json.loads(request.read())


async def test_search_sends_a_post_body(client, httpx_mock):
    httpx_mock.add_response(json=PROJECT_PAGE)
    await client.projects.search(
        filters=ProjectFilters(fiscal_years=[2023], org_states=["VT"]), page_size=2
    )
    request = last_request(httpx_mock)
    assert request.method == "POST"
    assert request.url.path == "/v2/projects/search"
    assert b"fiscal_years" in request.read()
    assert "application/json" in request.headers["content-type"]
    assert not request.url.params


async def test_body_keeps_paging_and_sort_top_level_and_nests_criteria(
    client, httpx_mock
):
    httpx_mock.add_response(json=PROJECT_PAGE)
    await client.projects.search(
        filters=ProjectFilters(fiscal_years=[2023]),
        sort="appl_id:desc",
        select=["ApplId", "ProjectNum"],
        page_size=50,
        page=3,
    )
    body = request_body(last_request(httpx_mock))
    assert body["criteria"] == {"fiscal_years": [2023]}
    assert body["offset"] == 100
    assert body["limit"] == 50
    assert body["include_fields"] == ["ApplId", "ProjectNum"]
    assert body["sort_field"] == "appl_id"
    assert body["sort_order"] == "desc"
    assert set(body) == {
        "criteria",
        "offset",
        "limit",
        "include_fields",
        "sort_field",
        "sort_order",
    }


async def test_sort_without_direction_omits_sort_order(client, httpx_mock):
    httpx_mock.add_response(json=PROJECT_PAGE)
    await client.projects.search(filters=None, sort="appl_id", page_size=1)
    body = request_body(last_request(httpx_mock))
    assert body["sort_field"] == "appl_id"
    assert "sort_order" not in body
    assert body["criteria"] == {}


async def test_sort_rejects_two_fields_and_a_bad_direction(client):
    with pytest.raises(ConfigurationError, match="one field"):
        await client.projects.search(sort=["appl_id", "fiscal_year"])
    with pytest.raises(ConfigurationError, match="asc or desc"):
        await client.projects.search(sort="appl_id:up")


async def test_filter_values_travel_as_native_json(client, httpx_mock):
    httpx_mock.add_response(json=PROJECT_PAGE)
    filters = ProjectFilters(
        fiscal_years=[2023],
        pi_names=[NameCriteria(any_name="smith")],
        advanced_text_search=AdvancedTextSearch(
            operator="and", search_field="projecttitle", search_text="brain disorder"
        ),
        full_study_sections=[StudySectionCriteria(srg_code="SBIA")],
        spending_categories={"values": [108], "match_all": False},
        award_amount_range={"min_amount": 500000.0},
        exclude_subprojects=True,
    )
    await client.projects.search(filters=filters, page_size=1)
    body = request_body(last_request(httpx_mock))["criteria"]
    assert body["pi_names"] == [{"any_name": "smith"}]
    assert body["advanced_text_search"] == {
        "operator": "and",
        "search_field": "projecttitle",
        "search_text": "brain disorder",
    }
    assert body["full_study_sections"] == [{"srg_code": "SBIA"}]
    assert body["spending_categories"] == {"values": [108], "match_all": False}
    assert body["award_amount_range"] == {"min_amount": 500000.0}
    assert body["exclude_subprojects"] is True
    assert body["fiscal_years"] == [2023]


async def test_none_filter_fields_are_dropped_and_empty_lists_are_kept(
    client, httpx_mock
):
    httpx_mock.add_response(json=PROJECT_PAGE)
    await client.projects.search(
        filters=ProjectFilters(fiscal_years=[], org_states=None), page_size=1
    )
    body = request_body(last_request(httpx_mock))["criteria"]
    assert body == {"fiscal_years": []}


async def test_params_pass_top_level_payload_keys(client, httpx_mock):
    httpx_mock.add_response(json=PROJECT_PAGE)
    await client.projects.search(
        page_size=1, params={"exclude_fields": ["AbstractText"]}
    )
    body = request_body(last_request(httpx_mock))
    assert body["exclude_fields"] == ["AbstractText"]
    assert body["criteria"] == {}


async def test_offset_and_limit_defaults(client, httpx_mock):
    httpx_mock.add_response(json=PROJECT_PAGE)
    await client.projects.search()
    body = request_body(last_request(httpx_mock))
    assert body["offset"] == 0
    assert body["limit"] == 50


async def test_publications_route_and_default_sort(client, httpx_mock):
    httpx_mock.add_response(json=PUB_PAGE)
    await client.publications.search(filters={"pmids": ["33298401"]}, page_size=5)
    request = last_request(httpx_mock)
    assert request.url.path == "/v2/publications/search"
    body = request_body(request)
    assert body["criteria"] == {"pmids": ["33298401"]}
    assert body["limit"] == 5


async def test_projects_offset_cap_is_14999(client):
    with pytest.raises(ConfigurationError, match="max_offset"):
        await client.projects.search(page=31, page_size=500)


async def test_publications_offset_cap_is_9999(client):
    with pytest.raises(ConfigurationError, match="max_offset"):
        await client.publications.search(page=21, page_size=500)


async def test_get_and_exists_are_unsupported(client):
    with pytest.raises(ConfigurationError, match="get"):
        await client.projects.get("9795459")
    with pytest.raises(ConfigurationError, match="exists"):
        await client.publications.exists("33298401")


async def test_batch_get_sends_the_plural_criteria_key(client, httpx_mock):
    page = {"meta": PROJECT_PAGE["meta"], "results": [PROJECT_PAGE["results"][0]]}
    httpx_mock.add_response(json=page)
    await client.projects.batch_get(["9795459"], field="appl_id")
    body = request_body(last_request(httpx_mock))
    assert body["criteria"] == {"appl_ids": ["9795459"]}
    assert body["limit"] == 1


async def test_publications_batch_fields(client, httpx_mock):
    httpx_mock.add_response(json=PUB_PAGE)
    await client.publications.batch_get(["UG1HD078437"], field="core_project_num")
    body = request_body(last_request(httpx_mock))
    assert body["criteria"] == {"core_project_nums": ["UG1HD078437"]}


async def test_publications_batch_sends_one_id_per_request(client, httpx_mock):
    httpx_mock.add_response(json=PUB_PAGE)
    httpx_mock.add_response(json=PUB_PAGE)
    await client.publications.batch_get(["24815056", "24806181"], field="pmid")
    bodies = [request_body(request) for request in httpx_mock.get_requests()]
    assert len(bodies) == 2
    assert {b["criteria"]["pmids"][0] for b in bodies} == {"24815056", "24806181"}
    assert all(b["limit"] == 1 for b in bodies)


async def test_batch_get_rejects_unmapped_fields(client):
    with pytest.raises(ConfigurationError, match="appl_id"):
        await client.publications.batch_get(["10426088"], field="appl_id")
    with pytest.raises(ConfigurationError, match="pmid"):
        await client.projects.batch_get(["24815056"], field="pmid")


def test_settings_defaults_and_env_prefix():
    settings = NihReporterSettings(_env_file=None)
    assert settings.max_requests_per_second == 1.0
    assert settings.max_concurrency == 1
    assert settings.model_config["env_prefix"] == "NIHREPORTER_"


@pytest.mark.parametrize(
    "resource_name,path",
    [("projects", "/v2/projects/search"), ("publications", "/v2/publications/search")],
)
async def test_count_reads_meta_total(client, httpx_mock, resource_name, path):
    page = PROJECT_PAGE if resource_name == "projects" else PUB_PAGE
    httpx_mock.add_response(json=page)
    total = await getattr(client, resource_name).count()
    assert total == page["meta"]["total"]
    assert last_request(httpx_mock).url.path == path

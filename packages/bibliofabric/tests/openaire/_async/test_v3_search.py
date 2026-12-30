"""V3 parameter-based search backend across all five OpenAIRE entity resources."""

from datetime import date

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.openaire import (
    DataSource,
    DataSourcesFilters,
    OpenAireClient,
    OpenAireSettings,
    Organization,
    OrganizationsFilters,
    Person,
    PersonsFilters,
    Project,
    ProjectsFilters,
    ResearchProduct,
    ResearchProductsFilters,
)

from .conftest import json_response, load, make_settings, params_of


@pytest.fixture
async def v3_client():
    """Anonymous client configured for OpenAIRE Graph API V3."""
    settings = make_settings(api_version="v3", mailto="team@example.org")
    async with OpenAireClient(settings=settings) as openaire:
        yield openaire


async def test_v3_research_products_search_and_model_validation(httpx_mock, v3_client):
    httpx_mock.add_response(**json_response(load("rp_page.json")))
    page = await v3_client.research_products.search(
        ResearchProductsFilters(
            organizations_id="openorgs____::123",
            pids_value="10.1234/abc",
            type=["publication", "dataset"],
            is_green=True,
            from_publication_date=date(2024, 1, 15),
            access_right="OPEN",
            authors_pid_id_orcid="0000-0001-2345-6789",
        ),
        query="quantum dots",
        sort="citation_count:desc",
        page_size=20,
        page=2,
    )
    request = httpx_mock.get_request()
    assert request.url.path == "/v3/research-products"
    params = params_of(request)
    assert "filter" not in params
    assert "mailto" not in params
    assert params["relOrganizationId"] == "openorgs____::123"
    assert params["pid"] == "10.1234/abc"
    assert request.url.params.get_list("type") == ["publication", "dataset"]
    assert params["isGreen"] == "true"
    assert params["fromPublicationDate"] == "2024-01-15"
    assert params["bestOpenAccessRightLabel"] == "OPEN"
    assert params["authorOrcid"] == "0000-0001-2345-6789"
    assert params["search"] == "quantum dots"
    assert params["sortBy"] == "citationCount DESC"
    assert params["pageSize"] == "20"
    assert params["page"] == "2"
    assert page.results
    assert all(isinstance(item, ResearchProduct) for item in page.results)


async def test_v3_projects_search_and_model_validation(httpx_mock, v3_client):
    httpx_mock.add_response(**json_response(load("projects_page.json")))
    page = await v3_client.projects.search(
        ProjectsFilters(
            funding_funder_shortname="NWO",
            project_status="ongoing",
            organization_id="openorgs____::456",
            start_year=[2023, 2024],
        ),
        sort="start_date:asc",
        page_size=10,
    )
    request = httpx_mock.get_request()
    assert request.url.path == "/v3/projects"
    params = params_of(request)
    assert "filter" not in params
    assert "mailto" not in params
    assert params["funderShortName"] == "NWO"
    assert params["projectStatus"] == "ongoing"
    assert params["relOrganizationId"] == "openorgs____::456"
    assert request.url.params.get_list("startYear") == ["2023", "2024"]
    assert params["sortBy"] == "startDate ASC"
    assert params["pageSize"] == "10"
    assert page.results
    assert all(isinstance(item, Project) for item in page.results)


async def test_v3_organizations_search_and_model_validation(httpx_mock, v3_client):
    httpx_mock.add_response(**json_response(load("organizations_page.json")))
    page = await v3_client.organizations.search(
        OrganizationsFilters(
            pids_value="https://ror.org/006hf6230",
            country_code="NL",
            legal_name="University of Twente",
        )
    )
    request = httpx_mock.get_request()
    assert request.url.path == "/v3/organizations"
    params = params_of(request)
    assert "filter" not in params
    assert "mailto" not in params
    assert params["pid"] == "https://ror.org/006hf6230"
    assert params["countryCode"] == "NL"
    assert params["legalName"] == "University of Twente"
    assert page.results
    assert all(isinstance(item, Organization) for item in page.results)


async def test_v3_data_sources_search_and_model_validation(httpx_mock, v3_client):
    httpx_mock.add_response(**json_response(load("data_sources_page.json")))
    page = await v3_client.data_sources.search(
        DataSourcesFilters(
            pids_value="re3data:123",
            official_name="Zenodo",
            country="CH",
            thematic=False,
        )
    )
    request = httpx_mock.get_request()
    assert request.url.path == "/v3/datasources"
    params = params_of(request)
    assert "filter" not in params
    assert "mailto" not in params
    assert params["pid"] == "re3data:123"
    assert params["officialName"] == "Zenodo"
    assert params["country"] == "CH"
    assert params["thematic"] == "false"
    assert page.results
    assert all(isinstance(item, DataSource) for item in page.results)


async def test_v3_persons_search_and_model_validation(httpx_mock, v3_client):
    httpx_mock.add_response(**json_response(load("persons_page.json")))
    page = await v3_client.persons.search(
        PersonsFilters(
            original_id="0000-0001-2345-6789",
            given_name="Ada",
            last_name="Lovelace",
        )
    )
    request = httpx_mock.get_request()
    assert request.url.path == "/v3/persons"
    params = params_of(request)
    assert "filter" not in params
    assert "mailto" not in params
    assert params["originalId"] == "0000-0001-2345-6789"
    assert params["givenName"] == "Ada"
    assert params["lastName"] == "Lovelace"
    assert page.results
    assert all(isinstance(item, Person) for item in page.results)


async def test_v3_iterate_uses_cursor_and_page_size(httpx_mock, v3_client):
    httpx_mock.add_response(**json_response(load("rp_cursor_p1.json")))
    httpx_mock.add_response(**json_response(load("rp_cursor_p2.json")))
    items = [
        item
        async for item in v3_client.research_products.iterate(
            ResearchProductsFilters(organizations_id="openorgs____::123"),
            page_size=50,
        )
    ]
    assert len(items) > 0
    assert all(isinstance(item, ResearchProduct) for item in items)
    first_req, second_req = httpx_mock.get_requests()
    assert first_req.url.path == "/v3/research-products"
    assert params_of(first_req)["cursor"] == "*"
    assert params_of(first_req)["pageSize"] == "50"
    assert params_of(first_req)["relOrganizationId"] == "openorgs____::123"
    assert "mailto" not in params_of(first_req)
    assert second_req.url.path == "/v3/research-products"
    assert params_of(second_req)["cursor"] != "*"


async def test_v3_batch_get_by_doi_and_orcid(httpx_mock, v3_client):
    rp_payload = load("rp_page.json")
    first_product = dict(rp_payload["results"][0])
    first_product["pids"] = [{"scheme": "doi", "value": "10.1234/v3-batch"}]
    httpx_mock.add_response(
        **json_response({"header": rp_payload["header"], "results": [first_product]})
    )
    found = await v3_client.research_products.batch_get_by_doi(
        ["10.1234/v3-batch", "10.9999/missing"]
    )
    req = httpx_mock.get_request()
    assert req.url.path == "/v3/research-products"
    assert req.url.params.get_list("pid") == ["10.1234/v3-batch", "10.9999/missing"]
    assert "filter" not in params_of(req)
    assert "10.1234/v3-batch" in found

    person_payload = load("persons_page.json")
    httpx_mock.add_response(**json_response(person_payload))
    await v3_client.persons.batch_get_by_orcid(["0000-0001-2345-6789"])
    person_req = httpx_mock.get_requests()[1]
    assert person_req.url.path == "/v3/persons"
    assert person_req.url.params.get_list("originalId") == ["0000-0001-2345-6789"]


async def test_v3_strips_explicit_mailto_and_rejects_facets_and_select(
    httpx_mock, v3_client
):
    httpx_mock.add_response(**json_response(load("rp_page.json")))
    await v3_client.research_products.search(params={"mailto": "explicit@example.org"})
    assert "mailto" not in params_of(httpx_mock.get_request())

    with pytest.raises(ConfigurationError, match="api_version='v4'"):
        await v3_client.projects.facets("funding.level0.id")

    with pytest.raises(ConfigurationError, match="field selection"):
        await v3_client.research_products.search(select=["id"])


async def test_api_version_from_env_and_constructor_kwarg(httpx_mock, monkeypatch):
    monkeypatch.setenv("OPENAIRE_API_VERSION", "v3")
    settings = OpenAireSettings(_env_file=None)
    assert settings.api_version == "v3"

    httpx_mock.add_response(**json_response(load("projects_page.json")))
    async with OpenAireClient(
        settings=make_settings(api_version="v4"), api_version="v3"
    ) as client:
        assert isinstance(client.settings, OpenAireSettings)
        assert client.settings.api_version == "v3"
        await client.projects.search()
    assert httpx_mock.get_request().url.path == "/v3/projects"

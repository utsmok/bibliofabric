"""Sub-route forwarding: paths, models, and guards (mocked)."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.ukrigtr import Fund, Organisation, Person, Project

from ..conftest import (
    FUND_ID,
    ORG_ID,
    PERSON_ID,
    PROJECT_ID,
    envelope,
    fund_record,
    load_fixture,
    organisation_record,
    person_record,
    project_record,
)


async def test_project_funds(httpx_mock, client):
    httpx_mock.add_response(json=envelope("fund", [fund_record()]))
    page = await client.projects.funds(PROJECT_ID)
    assert isinstance(page.results[0], Fund)
    assert page.results[0].value_pounds.amount == 250704
    request = httpx_mock.get_requests()[0]
    assert request.url.path == f"/gtr/api/projects/{PROJECT_ID}/funds"


async def test_project_persons(httpx_mock, client):
    httpx_mock.add_response(json=envelope("person", [person_record()]))
    page = await client.projects.persons(PROJECT_ID)
    assert isinstance(page.results[0], Person)
    assert httpx_mock.get_requests()[0].url.path.endswith("/persons")


async def test_project_organisations(httpx_mock, client):
    httpx_mock.add_response(json=envelope("organisation", [organisation_record()]))
    page = await client.projects.organisations(PROJECT_ID)
    assert isinstance(page.results[0], Organisation)
    assert httpx_mock.get_requests()[0].url.path.endswith("/organisations")


async def test_person_projects(httpx_mock, client):
    httpx_mock.add_response(json=envelope("project", [project_record()]))
    page = await client.persons.projects(PERSON_ID)
    assert isinstance(page.results[0], Project)
    path = httpx_mock.get_requests()[0].url.path
    assert path == f"/gtr/api/persons/{PERSON_ID}/projects"


async def test_person_organisations(httpx_mock, client):
    httpx_mock.add_response(json=envelope("organisation", [organisation_record()]))
    page = await client.persons.organisations(PERSON_ID)
    assert isinstance(page.results[0], Organisation)
    path = httpx_mock.get_requests()[0].url.path
    assert path == f"/gtr/api/persons/{PERSON_ID}/organisations"


async def test_organisation_funds(httpx_mock, client):
    httpx_mock.add_response(json=envelope("fund", [fund_record()]))
    page = await client.organisations.funds(ORG_ID)
    assert isinstance(page.results[0], Fund)
    path = httpx_mock.get_requests()[0].url.path
    assert path == f"/gtr/api/organisations/{ORG_ID}/funds"


async def test_organisation_persons(httpx_mock, client):
    httpx_mock.add_response(json=envelope("person", []))
    page = await client.organisations.persons(ORG_ID)
    assert page.results == []
    path = httpx_mock.get_requests()[0].url.path
    assert path == f"/gtr/api/organisations/{ORG_ID}/persons"


async def test_organisation_projects(httpx_mock, client):
    httpx_mock.add_response(json=envelope("project", [project_record()]))
    page = await client.organisations.projects(ORG_ID)
    assert isinstance(page.results[0], Project)
    path = httpx_mock.get_requests()[0].url.path
    assert path == f"/gtr/api/organisations/{ORG_ID}/projects"


async def test_sub_route_page_and_query_reach_the_request(httpx_mock, client):
    httpx_mock.add_response(json=envelope("person", []))
    await client.projects.persons(PROJECT_ID, query="smith", page=2, page_size=10)
    request = httpx_mock.get_requests()[0]
    assert request.url.params["q"] == "smith"
    assert request.url.params["p"] == "2"
    assert request.url.params["s"] == "10"


async def test_get_is_case_insensitive_upstream(httpx_mock, client):
    """The API answers for lower-case ids; the client sends them unchanged."""
    httpx_mock.add_response(json=project_record())
    project = await client.projects.get(PROJECT_ID.lower())
    assert project.id == PROJECT_ID
    path = httpx_mock.get_requests()[0].url.path
    assert path == f"/gtr/api/projects/{PROJECT_ID.lower()}"


async def test_exists_uses_head(httpx_mock, client):
    httpx_mock.add_response(status_code=200)
    assert await client.projects.exists(PROJECT_ID) is True
    request = httpx_mock.get_requests()[0]
    assert request.method == "HEAD"


async def test_exists_is_false_on_head_404(httpx_mock, client):
    httpx_mock.add_response(status_code=404, json={"text": "Not Found"})
    assert await client.projects.exists("nope") is False
    assert len(httpx_mock.get_requests()) == 1


async def test_fund_get(httpx_mock, client):
    httpx_mock.add_response(json=fund_record())
    fund = await client.funds.get(FUND_ID)
    assert fund.start is not None
    assert httpx_mock.get_requests()[0].url.path == f"/gtr/api/funds/{FUND_ID}"


async def test_project_outcomes_uses_outcomes_unwrapper(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("project_outcomes.json"))
    page = await client.projects.outcomes(PROJECT_ID)
    assert len(page.results) > 0
    assert httpx_mock.get_requests()[0].url.path == (
        f"/gtr/api/projects/{PROJECT_ID}/outcomes"
    )


async def test_configs_and_outcomes_unsupported_and_guards(client, httpx_mock):
    for method in ("search", "collect", "first", "count"):
        with pytest.raises(ConfigurationError):
            await getattr(client.configs, method)()
    with pytest.raises(ConfigurationError):
        client.configs.iterate()

    with pytest.raises(ConfigurationError):
        await client.outcomes.get("abc")
    with pytest.raises(ConfigurationError):
        await client.outcomes.exists("abc")
    with pytest.raises(ConfigurationError):
        client.outcomes.iterate()

    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.projects.funds("   ")
    httpx_mock.add_response(json=envelope("project", []))
    await client.projects.search(page_size=5)
    assert httpx_mock.get_requests()[-1].url.params["s"] == "10"


@pytest.mark.parametrize(
    "call",
    [
        lambda c: c.projects.funds("  "),
        lambda c: c.projects.persons(""),
        lambda c: c.projects.organisations("  "),
        lambda c: c.projects.outcomes(""),
        lambda c: c.persons.projects("  "),
        lambda c: c.persons.organisations(""),
        lambda c: c.organisations.funds("  "),
        lambda c: c.organisations.persons(""),
        lambda c: c.organisations.projects("  "),
    ],
)
async def test_blank_sub_route_ids_raise_before_any_request(client, httpx_mock, call):
    """Every sub-route validates its id where it builds the path."""
    with pytest.raises(ConfigurationError, match="non-empty"):
        await call(client)
    assert httpx_mock.get_requests() == []

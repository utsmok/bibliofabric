"""Unit tests for nihreporter review fixes."""

import json

from bibliofabric.nihreporter import AgencyIcFunding, Project


def test_project_optional_appl_id_and_float_costs():
    project = Project.model_validate({})
    assert project.appl_id is None
    funding = AgencyIcFunding.model_validate(
        {"total_cost": 12345.67, "direct_cost_ic": 10000.5, "indirect_cost_ic": 2345.17}
    )
    assert funding.total_cost == 12345.67


async def test_search_id_top_level_and_empty_select_omitted(client, httpx_mock):
    httpx_mock.add_response(json={"meta": {"total": 0}, "results": []})
    await client.projects.search(select=[], params={"search_id": "abc123"})
    body = json.loads(httpx_mock.get_request().content)
    assert body["search_id"] == "abc123"
    assert "search_id" not in body["criteria"]
    assert "include_fields" not in body

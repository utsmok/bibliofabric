"""Parsing of RAiD payloads into the typed models."""

import pytest

from bibliofabric.exceptions import ValidationError

from ..conftest import load_fixture, load_object


async def test_search_parses_a_page(client, httpx_mock):
    fixture = load_object("search_page.json")
    httpx_mock.add_response(json=fixture)
    page = await client.raids.search(page_size=100)
    assert page.total == fixture["totalCount"]
    assert page.next_cursor == fixture["pageInfo"]["endCursor"]
    assert page.meta["pageInfo"]["hasNextPage"] is True
    sources = page.meta["sources"]
    assert sources["included"][0]["agency"] == "RAiD AU"
    assert isinstance(sources["syncFrom"], str)
    raid = page.results[0]
    assert raid.id == fixture["raids"][0]["identifier"]["id"]
    assert raid.metadata.created == fixture["raids"][0]["metadata"]["created"]
    assert (
        raid.identifier.owner.service_point
        == (fixture["raids"][0]["identifier"]["owner"]["servicePoint"])
    )
    assert raid.title[0].text == fixture["raids"][0]["title"][0]["text"]
    assert raid.access.type.id == fixture["raids"][0]["access"]["type"]["id"]


async def test_get_parses_the_record(client, httpx_mock):
    fixture = load_object("raid.json")
    httpx_mock.add_response(json=fixture)
    raid = await client.raids.get("10.26259/488751")
    assert raid.identifier.license == fixture["identifier"]["license"]
    assert [c.id for c in raid.contributor] == [c["id"] for c in fixture["contributor"]]
    assert raid.date.start_date == fixture["date"]["startDate"]
    assert raid.date.end_date == fixture["date"].get("endDate")
    assert (
        raid.organisation[0].role[0].id == (fixture["organisation"][0]["role"][0]["id"])
    )


async def test_get_parses_alternate_identifiers(client, httpx_mock):
    fixture = load_object("raid_alternate.json")
    httpx_mock.add_response(json=fixture)
    raid = await client.raids.get("10.26259/488751")
    assert [entry.type for entry in raid.alternate_identifier] == [
        entry["type"] for entry in fixture["alternateIdentifier"]
    ]
    assert raid.alternate_url[0].url == fixture["alternateUrl"][0]["url"]


async def test_get_rejects_a_body_without_declared_keys(client, httpx_mock):
    httpx_mock.add_response(json={"bogus": {"nested": True}})
    with pytest.raises(ValidationError):
        await client.raids.get("10.26259/488751")


async def test_search_on_error_skip_collects_failures(client, httpx_mock):
    page = load_object("search_page.json")
    page["raids"][0] = {"identifier": 42, "metadata": {"created": 1}}
    httpx_mock.add_response(json=page)
    failures: list[ValidationError] = []
    results = await client.raids.search(
        page_size=100, on_error="skip", failures=failures
    )
    assert results.results == []
    assert len(failures) == 1


async def test_service_points_parse(client, httpx_mock):
    fixture = load_fixture("service_points.json")
    assert isinstance(fixture, list)
    httpx_mock.add_response(json=fixture)
    points = await client.service_points.list()
    assert [point.id for point in points] == [entry["id"] for entry in fixture]
    assert points[0].identifier_owner == fixture[0]["identifierOwner"]
    assert points[0].name == fixture[0]["name"]

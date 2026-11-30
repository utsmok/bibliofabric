"""Request shape and response parsing for the search route (mocked)."""

from pathlib import Path

import pytest

from bibliofabric import APIError, ConfigurationError, ValidationError
from bibliofabric.lobidgnd import GndFilter, GndResource

from ..conftest import compact_record, load_fixture, search_envelope

FIXTURES = Path(__file__).parents[1] / "fixtures"


async def test_search_sends_from_and_size(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([compact_record()], total=92423))

    page = await client.authorities.search(query="london", page_size=500)

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/gnd/search"
    assert request.url.params["q"] == "london"
    assert request.url.params["size"] == "500"
    assert request.url.params["from"] == "0"
    assert request.headers["Accept"] == "application/json"
    assert page.total == 92423
    assert isinstance(page.results[0], GndResource)
    assert page.page == 0


async def test_search_page_size_is_capped_at_1000(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([compact_record()]))
    await client.authorities.search(query="london", page_size=5000)
    assert httpx_mock.get_requests()[0].url.params["size"] == "1000"


async def test_search_offset_paging(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([compact_record()], offset=100))
    page = await client.authorities.search(query="london", page=1, page_size=100)
    assert httpx_mock.get_requests()[0].url.params["from"] == "100"
    assert page.page == 1


async def test_search_offset_is_capped_at_9999(client):
    with pytest.raises(ConfigurationError):
        await client.authorities.search(query="london", page=10, page_size=1000)


async def test_search_entity_type_filter(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([compact_record()]))

    await client.authorities.search(
        query="preferredName:Twain", filters=GndFilter(entity_type="Person")
    )

    request = httpx_mock.get_requests()[0]
    assert request.url.params["filter"] == "type:Person"
    assert request.url.params["q"] == "preferredName:Twain"


async def test_search_sort_is_sent_verbatim(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([compact_record()]))
    await client.authorities.search(query="scholl", sort="preferredName.keyword:asc")
    assert (
        httpx_mock.get_requests()[0].url.params["sort"] == "preferredName.keyword:asc"
    )


async def test_iterate_pages_until_exhausted(httpx_mock, client):
    records = [
        compact_record("118540238"),
        compact_record("4074335-4"),
        compact_record("118634423"),
    ]
    httpx_mock.add_response(json=search_envelope(records[:2], total=3))
    httpx_mock.add_response(json=search_envelope(records[2:], total=3))

    results = [
        record
        async for record in client.authorities.iterate(
            query="type:Country", page_size=2
        )
    ]

    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    assert requests[0].url.params["from"] == "0"
    assert requests[1].url.params["from"] == "2"
    assert requests[1].url.params["size"] == "2"
    assert [record.gnd_identifier for record in results] == [
        "118540238",
        "4074335-4",
        "118634423",
    ]


async def test_search_parses_a_real_member_record(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("search_person.json"))

    page = await client.authorities.search(query="preferredName:Twain", page_size=1)

    record = page.results[0]
    assert record.gnd_identifier == "121570924"
    assert record.preferred_name == "Twain, Shania"
    assert "DifferentiatedPerson" in record.type
    assert record.place_of_birth[0].label == "Windsor (Ontario)"
    assert record.profession_or_occupation[0].id.endswith("4051246-0")


async def test_validation_failure_is_reported_with_payload(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([{"gndIdentifier": 1}]))
    failures = []
    page = await client.authorities.search(
        query="x", on_error="skip", failures=failures
    )
    assert page.results == []
    assert len(failures) == 1
    assert isinstance(failures[0], ValidationError)
    assert failures[0].raw == {"gndIdentifier": 1}


async def test_count_uses_size_one(httpx_mock, client):
    httpx_mock.add_response(json=search_envelope([], total=209022))
    assert await client.authorities.count(query="*") == 209022
    assert httpx_mock.get_requests()[0].url.params["size"] == "1"


async def test_suggest_parses_the_bare_array(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("suggest.json"))
    suggestions = await client.authorities.suggest("Twain")
    request = httpx_mock.get_requests()[0]
    assert request.url.params["format"] == "json:suggest"
    assert suggestions[0].id == "https://d-nb.info/gnd/1229526226"
    assert suggestions[2].category == "Individualisierte Person"


async def test_suggest_with_fields(httpx_mock, client):
    httpx_mock.add_response(json=[])
    await client.authorities.suggest("Twain", fields=["preferredName"])
    request = httpx_mock.get_requests()[0]
    assert request.url.params["format"] == "json:preferredName"


async def test_suggest_rejects_a_non_array_body(httpx_mock, client):
    httpx_mock.add_response(json={"unexpected": "envelope"})
    with pytest.raises(APIError):
        await client.authorities.suggest("Twain")

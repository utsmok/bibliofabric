"""Other names, person items, bulk works, and the CSV search."""

import pytest

from bibliofabric import ConfigurationError, ValidationError
from bibliofabric.orcid.models import PersonAddress

from ..conftest import ORCID_ID, load_fixture

WORK = load_fixture("work.json")
ADDRESS = load_fixture("address.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


async def test_other_names_route(client, httpx_mock):
    httpx_mock.add_response(
        json={"other-name": [{"content": "T. B. Hickey", "put-code": 732912}]}
    )
    names = await client.person.other_names(ORCID_ID)
    assert last_request(httpx_mock).url.path == f"/v3.0/{ORCID_ID}/other-names"
    assert names is not None
    assert names.other_name[0].content == "T. B. Hickey"


async def test_person_item_route_and_kind_guard(client, httpx_mock):
    httpx_mock.add_response(json=ADDRESS["address"][0])
    item = await client.person.item(ORCID_ID, "address", 379780)
    assert last_request(httpx_mock).url.path == f"/v3.0/{ORCID_ID}/address/379780"
    assert isinstance(item, PersonAddress)
    assert item.put_code == 379780
    with pytest.raises(ConfigurationError):
        await client.person.item(ORCID_ID, "emails", 1)


async def test_person_item_non_object_body_raises_validation_error(client, httpx_mock):
    httpx_mock.add_response(json=[1, 2])
    with pytest.raises(ValidationError) as raised:
        await client.person.item(ORCID_ID, "address", 379780)
    assert raised.value.response is not None
    assert raised.value.status_code == 200


async def test_works_bulk_joins_put_codes_and_drops_error_entries(client, httpx_mock):
    error = {"error": {"response-code": 404, "developer-message": "not found"}}
    httpx_mock.add_response(json={"bulk": [{"work": WORK}, error]})
    works = await client.activities.works_bulk(ORCID_ID, [145464015, 1, 145464015])
    assert last_request(httpx_mock).url.path == f"/v3.0/{ORCID_ID}/works/145464015,1"
    assert len(works) == 1


async def test_works_bulk_splits_at_100_codes(client, httpx_mock):
    httpx_mock.add_response(json={"bulk": []}, is_reusable=True)
    await client.activities.works_bulk(ORCID_ID, range(1, 202))
    sizes = [
        len(request.url.path.rsplit("/", 1)[1].split(","))
        for request in httpx_mock.get_requests()
    ]
    # Chunks run concurrently, so the request order is not fixed.
    assert sorted(sizes) == [1, 100, 100]


async def test_works_bulk_rejects_bool_put_codes(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="must be int"):
        await client.activities.works_bulk(ORCID_ID, [145464015, True])
    assert not httpx_mock.get_requests()


async def test_works_bulk_non_dict_work_entry_raises_validation_error(
    client, httpx_mock
):
    httpx_mock.add_response(json={"bulk": [{"work": WORK}, {"work": "broken"}]})
    with pytest.raises(ValidationError) as raised:
        await client.activities.works_bulk(ORCID_ID, [145464015])
    assert raised.value.response is not None
    assert raised.value.raw == "broken"


async def test_works_bulk_without_bulk_raises_validation_error(client, httpx_mock):
    httpx_mock.add_response(json={"result": []})
    with pytest.raises(ValidationError, match="without 'bulk'") as raised:
        await client.activities.works_bulk(ORCID_ID, [145464015])
    assert raised.value.response is not None


async def test_wrong_shaped_record_raises_validation_error(client, httpx_mock):
    httpx_mock.add_response(json={"foo": "bar"})
    with pytest.raises(ValidationError) as raised:
        await client.records.get(ORCID_ID)
    assert raised.value.response is not None
    assert raised.value.status_code == 200


async def test_activity_item_non_object_body_raises_validation_error(
    client, httpx_mock
):
    httpx_mock.add_response(json=[1, 2])
    with pytest.raises(ValidationError) as raised:
        await client.activities.education(ORCID_ID, 85904)
    assert raised.value.response is not None


async def test_csv_search_sends_accept_and_columns(client, httpx_mock):
    httpx_mock.add_response(text="orcid,family-name\n0000-0003-4544-3254,Hickey\n")
    text = await client.records.csv(
        "family-name:hickey", select=["orcid", "family-name"], page_size=2
    )
    request = last_request(httpx_mock)
    assert request.url.path == "/v3.0/csv-search/"
    assert request.headers["accept"] == "text/csv"
    assert dict(request.url.params) == {
        "q": "family-name:hickey",
        "fl": "orcid,family-name",
        "rows": "2",
    }
    assert text.splitlines()[0] == "orcid,family-name"


async def test_csv_search_rejects_page_size_above_100(client):
    with pytest.raises(ConfigurationError, match="page_size above 100"):
        await client.records.csv("family-name:hickey", page_size=1000)


async def test_csv_search_rejects_blank_query(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="requires a non-blank query"):
        await client.records.csv("   ")
    assert not httpx_mock.get_requests()

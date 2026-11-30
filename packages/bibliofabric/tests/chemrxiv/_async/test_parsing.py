"""Parsing: real payloads served through the client, extra fields, errors."""

import json

import pytest

from bibliofabric import ValidationError
from bibliofabric.chemrxiv import Category, Item, License, Subject

from ..conftest import item, items_page, load_fixture

ITEM = load_fixture("item_by_id.json")
ITEM_PAGE = load_fixture("items_page.json")


async def test_item_page_parses(client, httpx_mock):
    httpx_mock.add_response(json=ITEM_PAGE)
    page = await client.items.search(page_size=2)
    assert len(page.results) == 2
    assert isinstance(page.results[0], Item)
    assert page.total == 23017
    assert page.next_cursor is None
    assert page.meta == {"totalCount": 23017}


async def test_item_record_fields(client, httpx_mock):
    httpx_mock.add_response(json=ITEM)
    record = await client.items.get(ITEM["id"])
    assert record.title == ITEM["title"]
    assert record.license is not None and record.license.name == "CC BY 4.0"
    assert record.subject.name == "Politics and International Relations"
    assert record.authors[0].orcid == ITEM["authors"][0]["orcid"]
    assert record.metrics is not None
    assert record.status == "PUBLISHED"
    assert record.publishedDate is not None


async def test_version_fields_are_strings(client, httpx_mock):
    httpx_mock.add_response(json=ITEM)
    record = await client.items.get(ITEM["id"])
    assert record.version == "1"
    ref = record.versionRefs[0]
    assert ref.itemId == ITEM["id"]
    assert ref.legacyId is None


async def test_extra_fields_are_absorbed(client, httpx_mock):
    payload = items_page([item("a" * 24, brandNewField={"nested": [1, 2]})])
    httpx_mock.add_response(json=payload)
    page = await client.items.search()
    assert page.results[0].model_extra["brandNewField"] == {"nested": [1, 2]}


async def test_bad_record_raises_validation_error(client, httpx_mock):
    payload = items_page([{"id": "a" * 24, "statusDate": "not a date"}])
    httpx_mock.add_response(json=payload)
    with pytest.raises(ValidationError) as excinfo:
        await client.items.search()
    assert excinfo.value.raw is not None


async def test_gained_ethics_approval_keeps_the_wire_value(client, httpx_mock):
    httpx_mock.add_response(json=ITEM)
    record = await client.items.get(ITEM["id"])
    assert record.gainedEthicsApproval == ITEM["gainedEthicsApproval"]


def test_categories_parse_from_the_route_envelope():
    data = load_fixture("categories.json")
    parsed = [Category.model_validate(entry) for entry in data["categories"]]
    assert parsed[0].count == data["categories"][0]["count"]
    assert parsed[0].parentId == data["categories"][0]["parentId"]


def test_subjects_parse_from_the_route_envelope():
    data = load_fixture("subjects.json")
    parsed = [Subject.model_validate(entry) for entry in data["subjects"]]
    assert all(entry.name for entry in parsed)


def test_licenses_parse_from_the_route_envelope():
    data = load_fixture("licenses.json")
    parsed = [License.model_validate(entry) for entry in data["licenses"]]
    assert parsed[0].url == data["licenses"][0]["url"]


def test_event_group_and_sponsors_parse():
    item_record = json.loads(json.dumps(ITEM))
    item_record["event"] = {
        "id": "6aa937284770e67d92ce0358",
        "eventGroup": {
            "id": "5f875bdb22658e001959b4a2",
            "name": "Cambridge Language Sciences",
        },
        "title": "Annual Symposium",
        "sponsors": [
            {
                "id": "6aa9384d4770e67d9",
                "text": "A publisher",
                "url": None,
                "asset": None,
            }
        ],
    }
    parsed = Item.model_validate(item_record)
    event = parsed.event
    assert event is not None
    assert event.eventGroup is not None
    assert event.eventGroup.name == "Cambridge Language Sciences"
    assert event.sponsors[0].text == "A publisher"

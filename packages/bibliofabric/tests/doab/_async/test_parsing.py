"""Parsing: search results, handle routes, unwrapper guards, export records."""

import pytest

from bibliofabric import APIError
from bibliofabric.doab import DoabWork
from bibliofabric.dspace import DspaceUnwrapper
from bibliofabric.export.record import as_record

from ..conftest import HANDLE, load_fixture

ITEM = load_fixture("item.json")
SEARCH_PAGE = load_fixture("search_page.json")


async def test_search_validates_items(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE)
    page = await client.works.search(query="nourishment")
    assert page.total is None
    assert page.next_cursor is None
    work = page.results[0]
    assert isinstance(work, DoabWork)
    assert work.handle == HANDLE
    assert work.title == "A World of Nourishment"
    assert work.year == 2016
    assert work.isbns == ["9788867055432"]
    assert work.work_type == "book"
    assert work.bitstreams[0].url.startswith("/rest/bitstreams/")


async def test_by_handle_validates_the_item(client, httpx_mock):
    httpx_mock.add_response(json=ITEM)
    work = await client.works.by_handle(
        HANDLE, params={"expand": "metadata,bitstreams"}
    )
    assert work.uuid == ITEM["uuid"]
    assert work.authors == ["Cinzia Pieruccini", "Paola M. Rossi"]


async def test_non_array_body_is_an_error_not_an_empty_page(client, httpx_mock):
    httpx_mock.add_response(json={"objects": []})
    with pytest.raises(APIError, match="JSON array"):
        await client.works.search(query="nourishment")


def test_unwrapper_rejects_non_list_body():
    with pytest.raises(APIError):
        DspaceUnwrapper().results({"total": 0})


def test_export_adapter_registers_doab_work():
    work = DoabWork.model_validate(ITEM)
    record = as_record(work)
    assert record.source == "doab"
    assert record.source_id == HANDLE
    assert record.type == "book"
    assert record.authors[0].name == "Cinzia Pieruccini"
    assert record.year == 2016
    assert record.isbns == ("9788867055432",)
    assert record.extra["handle"] == HANDLE

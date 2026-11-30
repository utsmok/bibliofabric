"""The sync client works when called from inside a running event loop.

Lives outside ``tests/_async/`` on purpose: it only makes sense for the sync
variant, so the generator does not copy it.
"""

import asyncio

from bibliofabric.chemrxiv import ChemRxivSyncClient

from .conftest import item, items_page, load_fixture


def test_sync_client_inside_running_loop(httpx_mock, settings):
    httpx_mock.add_response(json=items_page([item("a" * 24)]))
    httpx_mock.add_response(json=load_fixture("item_by_id.json"))

    async def main():
        assert asyncio.get_running_loop()  # we really are on a loop
        with ChemRxivSyncClient(settings=settings) as client:
            page = client.items.search(page_size=1)
            record = client.items.get("0" * 24)
        return page, record

    page, record = asyncio.run(main())
    assert page.results[0].id == "a" * 24
    assert record.title == load_fixture("item_by_id.json")["title"]
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == [
        "/engage/chemrxiv/public-api/v1/items",
        "/engage/chemrxiv/public-api/v1/items/000000000000000000000000",
    ]

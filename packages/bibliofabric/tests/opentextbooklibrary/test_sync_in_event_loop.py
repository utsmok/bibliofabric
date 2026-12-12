"""The sync client works when called from inside a running event loop.

Lives outside ``tests/_async/`` on purpose: it only makes sense for the sync
variant, so the generator does not copy it.
"""

import asyncio

from bibliofabric.opentextbooklibrary import OpenTextbookLibrarySyncClient

from .conftest import load_fixture, search_page


def test_sync_client_inside_running_loop(httpx_mock, settings):
    httpx_mock.add_response(
        json=search_page(load_fixture("search_page.json")["data"], 2055)
    )
    httpx_mock.add_response(json=load_fixture("textbook_detail.json"))

    async def main():
        assert asyncio.get_running_loop()  # we really are on a loop
        with OpenTextbookLibrarySyncClient(settings=settings) as client:
            page = client.textbooks.search(query="chemistry")
            textbook = client.textbooks.get(4)
        return page.total, textbook.id

    total, textbook_id = asyncio.run(main())
    assert total == 2055
    assert textbook_id == 4
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == [
        "/opentextbooks/textbooks.json",
        "/opentextbooks/textbooks/4.json",
    ]

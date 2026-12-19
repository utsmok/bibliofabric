"""The sync client works when called from inside a running event loop.

Lives outside ``tests/_async/`` on purpose: it only makes sense for the sync
variant, so the generator does not copy it.
"""

import asyncio

from bibliofabric.openstax import OpenStaxSyncClient

from .conftest import book_detail, books_page


def test_sync_client_inside_running_loop(httpx_mock, settings):
    httpx_mock.add_response(json=books_page())
    httpx_mock.add_response(json=book_detail())

    async def main():
        assert asyncio.get_running_loop()  # we really are on a loop
        with OpenStaxSyncClient(settings=settings) as client:
            page = client.books.search()
            book = client.books.get(873)
        return page.results[0].id, book.title

    first_id, title = asyncio.run(main())
    assert first_id == 873
    assert title == "Additive Manufacturing Essentials"
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths[0].endswith("/pages/")
    assert paths[1].endswith("/pages/873/")

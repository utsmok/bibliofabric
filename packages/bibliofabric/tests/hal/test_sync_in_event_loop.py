"""The sync client works when called from inside a running event loop.

Lives outside ``tests/_async/`` on purpose: it only makes sense for the sync
variant, so the generator does not copy it.
"""

import asyncio

from bibliofabric.hal import HalSyncClient

from .conftest import document_record, search_envelope


def test_sync_client_inside_running_loop(httpx_mock, settings):
    httpx_mock.add_response(json=search_envelope([document_record()], num_found=1))

    async def main():
        assert asyncio.get_running_loop()  # we really are on a loop
        with HalSyncClient(settings=settings) as client:
            page = client.documents.search(query="microbiology", page_size=1)
        return page.total, page.results[0].docid

    total, docid = asyncio.run(main())
    assert total == 1
    assert docid == "3923934"
    assert httpx_mock.get_requests()[0].url.path == "/search/"

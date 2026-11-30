"""The sync client works when called from inside a running event loop.

Lives outside ``tests/_async/`` on purpose: it only makes sense for the sync
variant, so the generator does not copy it.
"""

import asyncio

from bibliofabric.jufo import JufoSyncClient

from .conftest import channel, load_fixture


def test_sync_client_inside_running_loop(httpx_mock, settings):
    httpx_mock.add_response(json=[channel()])
    httpx_mock.add_response(json=load_fixture("hits_name.json"))

    async def main():
        assert asyncio.get_running_loop()  # we really are on a loop
        with JufoSyncClient(settings=settings) as client:
            record = client.channels.get("64592")
            page = client.journals.search(query="artificial intelligence")
        return record.jufo_id, len(page.results)

    record_id, hits = asyncio.run(main())
    assert record_id == "64592"
    assert hits == 3
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == ["/v1.1/kanava/64592", "/v1.1/etsi.php"]

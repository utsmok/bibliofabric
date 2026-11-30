"""The sync client works when called from inside a running event loop.

Lives outside ``tests/_async/`` on purpose: it only makes sense for the sync
variant, so the generator does not copy it.
"""

import asyncio

from bibliofabric.inspirehep import InspireHepSyncClient

from .conftest import envelope, literature_hit, load_fixture


def test_sync_client_inside_running_loop(httpx_mock, settings):
    httpx_mock.add_response(json=load_fixture("literature.json"))
    httpx_mock.add_response(json=envelope([literature_hit(4328)]))

    async def main():
        assert asyncio.get_running_loop()  # we really are on a loop
        with InspireHepSyncClient(settings=settings) as client:
            record = client.literature.get(451647)
            page = client.literature.search(query="hep-th")
        return record.control_number, page.total

    control_number, total = asyncio.run(main())
    assert control_number == 451647
    assert total == 1
    paths = [request.url.path for request in httpx_mock.get_requests()]
    assert paths == ["/api/literature/451647", "/api/literature"]

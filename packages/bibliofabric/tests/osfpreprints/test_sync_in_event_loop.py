"""The sync client works when called from inside a running event loop.

Lives outside ``tests/_async/`` on purpose: it only makes sense for the sync
variant, so the generator does not copy it.
"""

import asyncio

from bibliofabric.osfpreprints import OsfPreprintsSyncClient

from .conftest import envelope, preprint_record


def test_sync_client_inside_running_loop(httpx_mock, settings):
    httpx_mock.add_response(json=envelope([preprint_record("muryv_v2")], total=207068))
    httpx_mock.add_response(json=envelope([], total=32))

    async def main():
        assert asyncio.get_running_loop()  # we really are on a loop
        with OsfPreprintsSyncClient(settings=settings) as client:
            page = client.preprints.search()
            providers = client.providers.count()
        return page.results[0].id, page.total, providers

    first_id, total, providers = asyncio.run(main())
    assert first_id == "muryv_v2"
    assert total == 207068
    assert providers == 32
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == ["/v2/preprints/", "/v2/providers/preprints/"]

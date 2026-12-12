"""The sync client works when called from inside a running event loop.

Lives outside ``tests/_async/`` on purpose: it only makes sense for the sync
variant, so the generator does not copy it.
"""

import asyncio

from bibliofabric.wanfang import WanfangSyncClient

from .conftest import API_KEY, load_fixture


def test_sync_client_inside_running_loop(httpx_mock, settings):
    httpx_mock.add_response(json=load_fixture("search_live.json"))

    async def main():
        assert asyncio.get_running_loop()  # we really are on a loop
        with WanfangSyncClient(settings=settings, api_key=API_KEY) as client:
            result = client.works.search(query="数字治理", page_size=2)
        return result.total

    assert asyncio.run(main()) == 2104
    assert httpx_mock.get_requests()[0].url.path == "/openwanfang/getQuery"

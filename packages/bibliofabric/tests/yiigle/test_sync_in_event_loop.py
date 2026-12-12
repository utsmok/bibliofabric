"""The sync client works when called from inside a running event loop.

Lives outside ``tests/_async/`` on purpose: it only makes sense for the sync
variant, so the generator does not copy it.
"""

import asyncio

from bibliofabric.yiigle import YiigleSyncClient

from .conftest import load_fixture


def test_sync_client_inside_running_loop(httpx_mock, settings):
    page = load_fixture("search_page.json")
    httpx_mock.add_response(json=page)

    async def main():
        assert asyncio.get_running_loop()  # we really are on a loop
        with YiigleSyncClient(settings=settings) as client:
            result = client.works.search(query="全科医学", page_size=4)
        return result.total

    assert asyncio.run(main()) == 1774
    assert httpx_mock.get_requests()[0].url.path == "/apiVue/search/searchList"

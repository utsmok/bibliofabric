"""The sync client works when called from inside a running event loop.

Lives outside ``tests/_async/`` on purpose: it only makes sense for the sync
variant, so the generator does not copy it.
"""

import asyncio

from bibliofabric.raid import RaidSyncClient

from .conftest import load_fixture, load_object


def test_sync_client_inside_running_loop(httpx_mock, settings):
    httpx_mock.add_response(json=load_fixture("search_page.json"))
    httpx_mock.add_response(json=load_fixture("raid.json"))

    async def main():
        assert asyncio.get_running_loop()  # we really are on a loop
        with RaidSyncClient(settings=settings) as client:
            page = client.raids.search(page_size=1)
            raid = client.raids.get("10.26259/488751")
        return page.total, raid.id

    total, raid_id = asyncio.run(main())
    assert total == load_object("search_page.json")["totalCount"]
    assert raid_id == "https://raid.org/10.26259/488751"
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == ["/raid", "/raid/10.26259/488751"]

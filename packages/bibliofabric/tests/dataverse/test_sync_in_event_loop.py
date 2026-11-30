"""The sync client works when called from inside a running event loop.

Lives outside ``tests/_async/`` on purpose: it only makes sense for the sync
variant, so the generator does not copy it.
"""

import asyncio

from bibliofabric.dataverse import DataverseSyncClient

from .conftest import DATASET_ID, dataset, search_envelope, search_item


def test_sync_client_inside_running_loop(httpx_mock, settings):
    httpx_mock.add_response(json=dataset())
    httpx_mock.add_response(json=search_envelope([search_item("dataset")]))

    async def main():
        assert asyncio.get_running_loop()  # we really are on a loop
        with DataverseSyncClient(settings=settings) as client:
            got = client.datasets.get(DATASET_ID)
            page = client.search.search(query="*", type="dataset")
        return got.id, page.total

    dataset_id, total = asyncio.run(main())
    assert dataset_id == DATASET_ID
    assert total == 1
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == [
        f"/api/v1/datasets/{DATASET_ID}",
        "/api/v1/search",
    ]

"""The sync client works when called from inside a running event loop.

Lives outside ``tests/_async/`` on purpose: it only makes sense for the sync
variant, so the generator does not copy it.
"""

import asyncio

from bibliofabric.icite import ICiteSyncClient

from .conftest import load_fixture


def test_sync_client_inside_running_loop(httpx_mock, settings):
    publication = load_fixture("publication.json")
    batch = load_fixture("pubs_batch.json")
    httpx_mock.add_response(json={"data": [publication]})
    httpx_mock.add_response(json={"data": batch["data"][:2]})

    async def main():
        assert asyncio.get_running_loop()  # we really are on a loop
        with ICiteSyncClient(settings=settings) as client:
            record = client.pubs.get("22897185")
            result = client.pubs.batch_get_by_pmid(
                ["22897185", str(batch["data"][1]["pmid"])]
            )
        return record.pmid, sorted(result)

    pmid, keys = asyncio.run(main())
    assert pmid == publication["pmid"]
    assert keys == sorted({"22897185", str(batch["data"][1]["pmid"])})
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == ["/api/pubs/22897185", "/api/pubs"]

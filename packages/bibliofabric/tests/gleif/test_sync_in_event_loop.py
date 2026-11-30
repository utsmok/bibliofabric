"""The sync client works when called from inside a running event loop.

Lives outside ``tests/_async/`` on purpose: it only makes sense for the sync
variant, so the generator does not copy it.
"""

import asyncio

from bibliofabric.gleif import GleifSyncClient

from .conftest import envelope, lei_record


def test_sync_client_inside_running_loop(httpx_mock, settings):
    httpx_mock.add_response(json={"data": lei_record()})
    httpx_mock.add_response(
        json=envelope([lei_record("549300O2RJD085G2U755")], total=1)
    )

    async def main():
        assert asyncio.get_running_loop()  # we really are on a loop
        with GleifSyncClient(settings=settings) as client:
            record = client.lei_records.get("529900IYQRX2JSSIZA36")
            page = client.lei_records.search({"country": "DE"})
        return record.lei, page.total

    record_lei, total = asyncio.run(main())
    assert record_lei == "529900IYQRX2JSSIZA36"
    assert total == 1

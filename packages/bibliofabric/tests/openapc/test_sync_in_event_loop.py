"""The sync client works when called from inside a running event loop.

Lives outside ``tests/_async/`` on purpose: it only makes sense for the sync
variant, so the generator does not copy it.
"""

import asyncio

from bibliofabric.openapc import OpenapcSyncClient

from .conftest import CONCEPT_ID, LATEST_VERSION, RECORD_ID, load_fixture


def test_sync_client_inside_running_loop(httpx_mock, settings):
    httpx_mock.add_response(
        status_code=302, headers={"Location": f"/api/records/{RECORD_ID}"}
    )
    httpx_mock.add_response(json=load_fixture("release_latest.json"))

    async def main():
        assert asyncio.get_running_loop()  # we really are on a loop
        with OpenapcSyncClient(settings=settings) as client:
            return client.releases.latest()

    release = asyncio.run(main())
    assert release.record_id == RECORD_ID
    assert release.version == LATEST_VERSION
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == [f"/api/records/{CONCEPT_ID}", f"/api/records/{RECORD_ID}"]

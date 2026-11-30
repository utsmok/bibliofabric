"""The sync client works when called from inside a running event loop.

Lives outside ``tests/_async/`` on purpose: it only makes sense for the sync
variant, so the generator does not copy it.
"""

import asyncio

from bibliofabric.mesh import MeshSyncClient

from .conftest import hit, load_fixture


def test_sync_client_inside_running_loop(httpx_mock, settings):
    httpx_mock.add_response(json=[hit("D000001", "Calcimycin")])
    httpx_mock.add_response(json=load_fixture("descriptor_record.json"))

    async def main():
        assert asyncio.get_running_loop()  # we really are on a loop
        with MeshSyncClient(settings=settings) as client:
            hits = client.lookup.descriptors("Calcimycin")
            record = client.records.get("D000001")
        return hits[0].label, record.identifier

    label, identifier = asyncio.run(main())
    assert label == "Calcimycin"
    assert identifier == "D000001"
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == ["/mesh/lookup/descriptor", "/mesh/D000001.json"]

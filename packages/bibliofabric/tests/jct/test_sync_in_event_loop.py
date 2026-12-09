"""The sync client works when called from inside a running event loop.

Lives outside ``tests/_async/`` on purpose: it only makes sense for the sync
variant, so the generator does not copy it.
"""

import asyncio

from bibliofabric.jct import JctSyncClient

from .conftest import load_bytes

INDEX = load_bytes("index_head.csv")
ASME = load_bytes("sheet_asme2025delft.csv")


def test_sync_client_inside_running_loop(httpx_mock, settings):
    httpx_mock.add_response(
        status_code=307,
        headers={"Location": "https://fixtures.googleusercontent.com/pub/x"},
    )
    httpx_mock.add_response(content=INDEX)
    httpx_mock.add_response(
        status_code=307,
        headers={"Location": "https://fixtures.googleusercontent.com/pub/y"},
    )
    httpx_mock.add_response(content=ASME)

    async def main():
        assert asyncio.get_running_loop()  # we really are on a loop
        with JctSyncClient(settings=settings) as client:
            entries = client.agreements.list()
            sheet = client.sheets.fetch(entries[0].data_url)
        return entries, sheet

    entries, sheet = asyncio.run(main())
    assert entries[0].esac_id == "iwa2024eifl"
    assert sheet.rows[0].journal_name == "Applied Mechanics Reviews"
    assert sheet.content == ASME
    hosts = [r.url.host for r in httpx_mock.get_requests()]
    assert hosts == [
        "docs.google.com",
        "fixtures.googleusercontent.com",
        "docs.google.com",
        "fixtures.googleusercontent.com",
    ]

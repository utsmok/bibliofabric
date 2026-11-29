"""Talk to the Zenodo OAI-PMH endpoint: identify, formats, records.

Every OAI-PMH verb of Zenodo is wrapped on ``client.oai``; the public
endpoint needs no token.

Run: uv run python packages/bibliofabric/examples/zenodo/oaipmh.py
"""

import asyncio

from bibliofabric.zenodo import ZenodoClient

#: How many identifiers the bounded iteration walks before stopping.
MAX_IDENTIFIERS = 5


async def main() -> None:
    async with ZenodoClient() as client:
        identify = await client.oai.identify()
        assert identify.identify is not None
        print("repository:", identify.identify.repository_name)
        print("earliest datestamp:", identify.identify.earliest_datestamp)

        formats = await client.oai.list_metadata_formats()
        print("metadata formats:", [f.metadata_prefix for f in formats.formats])

        page = await client.oai.list_records("oai_dc")
        print(f"first ListRecords page: {len(page.records)} records")
        for record in page.records[:3]:
            assert record.header is not None
            print(" ", record.header.identifier, record.header.datestamp)

        # iterate_records() follows resumption tokens; stop after a few.
        count = 0
        async for record in client.oai.iterate_records("oai_dc"):
            assert record.header is not None
            print("iterated", record.header.identifier)
            count += 1
            if count == MAX_IDENTIFIERS:
                break

        # GetRecord needs the full OAI identifier of one record.
        headers = [r.header.identifier for r in page.records if r.header]
        if headers and headers[0] is not None:
            response = await client.oai.get_record(headers[0], "oai_dc")
            assert response.record is not None
            metadata = response.record.metadata or ""
            print("GetRecord metadata is XML:", metadata[:80])


if __name__ == "__main__":
    asyncio.run(main())

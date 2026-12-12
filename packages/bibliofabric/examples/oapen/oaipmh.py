"""Harvest OAPEN through its OAI-PMH endpoint.

Run: uv run python packages/bibliofabric/examples/oapen/oaipmh.py

The OAI endpoint answers from any network, including datacenter addresses
that the REST API gates. Harvest with the ``xoai`` prefix: ``oai_dc`` drops
DOIs and ``dc.type``.
"""

import asyncio

from bibliofabric.oapen import OapenClient, OapenWork

#: How many records the bounded iteration walks before stopping.
MAX_RECORDS = 5


async def main() -> None:
    async with OapenClient() as client:
        identify = await client.oai.identify()
        assert identify.identify is not None
        print("repository:", identify.identify.repository_name)

        formats = await client.oai.list_metadata_formats()
        print("metadata formats:", [f.metadata_prefix for f in formats.formats])

        count = 0
        async for record in client.oai.iterate_records("xoai"):
            if record.header is not None and record.header.deleted:
                continue
            if record.metadata is None:
                continue
            book = OapenWork.from_oai(record)
            print(book.handle, "|", book.work_type, "|", book.title)
            count += 1
            if count == MAX_RECORDS:
                break


if __name__ == "__main__":
    asyncio.run(main())

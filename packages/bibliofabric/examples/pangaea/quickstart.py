"""Core bibliofabric.pangaea usage: read a dataset, search, harvest.

PANGAEA needs no credentials.

Run: uv run python packages/bibliofabric/examples/pangaea/quickstart.py
"""

import asyncio
import re

from bibliofabric.pangaea import PangaeaClient, downloadable_renditions, oai_identifier

# A table dataset, a publication series, and a dataset under moratorium.
LEAF = "10.1594/PANGAEA.962980"
MORATORIUM = "10.1594/PANGAEA.996035"


async def main() -> None:
    async with PangaeaClient() as client:
        # The DOI landing answers a schema.org Dataset as JSON-LD.
        ds = await client.datasets.get(LEAF.lower())  # any case; the client normalizes
        print(ds.doi, "|", ds.name)
        print(" published", ds.date_published, "| license", ds.license)
        print(" creators:", [c.name for c in ds.creator][:3], "...")
        print(
            " size:",
            ds.size.value if ds.size else None,
            ds.size.unit_text if ds.size else None,
        )
        geo = ds.spatial_coverage.geo if ds.spatial_coverage else None
        print(" point:", geo.latitude if geo else None, geo.longitude if geo else None)
        print(" variables:", [v.name for v in ds.variable_measured])

        # The HTML view is left out; a table has one download.
        for rendition in downloadable_renditions(ds):
            print(" download:", rendition.encoding_format, rendition.content_url)

        # The search index takes a Lucene query; quote a slash.
        page = await client.metadata.search(
            query='foraminifera AND "Mg/Ca"', page_size=5
        )
        print("search total:", page.total)
        for hit in page:
            print(" ", hit.id, hit.status, "|", hit.login_option, "|", hit.title)

        # The OAI-PMH provider carries the moratorium end date; the landing does not.
        answer = await client.oai.get_record(
            oai_identifier(MORATORIUM), metadata_prefix="pan_md"
        )
        record = answer.record
        metadata = (record.metadata if record is not None else None) or ""
        print(
            " moratorium until:",
            re.search(r'key="moratoriumUntil" value="([^"]+)"', metadata),
        )
        formats = await client.oai.list_metadata_formats()
        print(" oai prefixes:", [f.metadata_prefix for f in formats.formats])


if __name__ == "__main__":
    asyncio.run(main())

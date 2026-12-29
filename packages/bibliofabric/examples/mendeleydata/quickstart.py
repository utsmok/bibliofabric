"""Look up Mendeley Data datasets by DOI and list the files of a version.

The public API needs no credentials.

Run: uv run python packages/bibliofabric/examples/mendeleydata/quickstart.py
"""

import asyncio

from bibliofabric.mendeleydata import MendeleyDataClient, normalize_mendeley_data_doi

DOI = "10.17632/2ysyhzww6t"


async def main() -> None:
    async with MendeleyDataClient() as client:
        # The unversioned DOI answers the latest version; its record carries
        # the files of that version across every folder.
        latest = await client.datasets.get_by_doi(DOI)
        print(f"{latest.versioned_doi}: {latest.name}")
        print(
            f"version {latest.version}, {len(latest.files)} files, {latest.size} bytes"
        )
        for file in latest.files:
            details = file.content_details
            print(" ", file.filename, details and details.content_type)

        # The versioned DOI answers that version, and the normalizer splits
        # it into the dataset id and the version. Older records carry no
        # files, so the files route lists them folder by folder.
        first = normalize_mendeley_data_doi(f"{DOI}.1")
        older = await client.datasets.get_by_doi(first.versioned_doi or DOI)
        versions = await client.datasets.versions(first.dataset_id)
        print("versions:", [v.version for v in versions])
        root = await client.datasets.files(
            first.dataset_id, folder_id="root", version=1
        )
        print(f"version {older.version}, root folder:", [f.filename for f in root])

        snapshot = await client.datasets.snapshot(first.dataset_id)
        licence = snapshot.licence and snapshot.licence.short_name
        print("registered:", snapshot.doi, "| licence:", licence)

        metrics = await client.metrics.get(first.dataset_id)
        print(
            f"{metrics.dataset_views} views, {metrics.dataset_file_downloads} file downloads"
        )

        if latest.customer_id:
            customer = await client.customers.get(latest.customer_id)
            print("tenant:", customer.name)


if __name__ == "__main__":
    asyncio.run(main())

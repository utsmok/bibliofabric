"""Search Dataverse datasets, fetch one, and read its typed metadata.

Public reads need no API key; set the optional ``DATAVERSE_API_KEY`` to
read unpublished or restricted data. Pass ``base_url=`` to point the
client at another Dataverse installation.

Run: uv run python packages/bibliofabric/examples/dataverse/quickstart.py
"""

import asyncio

from bibliofabric.dataverse import DataverseClient


async def main() -> None:
    async with DataverseClient() as client:
        page = await client.search.search(
            query="replication data",
            type="dataset",
            sort="date:desc",
            page_size=5,
            show_entity_ids=True,
        )
        print(f"{page.total} datasets match")
        for result in page.results:
            print(" ", result.global_id, result.name)

        first = page.results[0]
        # get() accepts the numeric id or the doi: persistent id.
        pid = first.global_id
        assert pid is not None
        dataset = await client.datasets.get(pid)
        latest = dataset.latest_version
        print("fetched", dataset.persistent_id, latest and latest.version)

        # The metadata blocks keep the API's typed field values:
        # typeName, multiple, typeClass, and the raw value.
        version = await client.datasets.version(pid, ":latest")
        block = (version.metadata_blocks or {})["citation"]
        for entry in block.fields[:3]:
            print(" ", entry.type_name, entry.type_class, str(entry.value)[:60])

        print("server", (await client.info.server()).server)
        print(
            "datasets on this installation",
            (await client.metrics.get("datasets")).count,
        )


if __name__ == "__main__":
    asyncio.run(main())

"""Core bibliofabric.sciencedatabank usage: resolve a DOI, list its files.

Neither scidb.cn nor DataCite needs credentials.

Run: uv run python packages/bibliofabric/examples/sciencedatabank/quickstart.py
"""

import asyncio

from bibliofabric.sciencedatabank import ScienceDataBankClient

DOI = "10.57760/sciencedb.018bv"


async def main() -> None:
    async with ScienceDataBankClient() as client:
        # The DOI record at DataCite names the dataSetId and the version.
        header = await client.datasets.resolve(DOI)
        print(header.doi, "version", header.version)
        print(" dataSetId:", header.dataset_id)
        print(" title:", header.title)

        # resolve() raises when the landing URL names no dataSetId.
        dataset_id = header.dataset_id
        assert dataset_id is not None
        # The tree of the version DataCite names, folders and files.
        entries = await client.datasets.files(dataset_id, version=header.version)
        folders = [entry for entry in entries if entry.dir]
        files = [entry for entry in entries if entry.is_file]
        print(f" {len(folders)} folders, {len(files)} files")
        for entry in files[:3]:
            print("  ", entry.path, entry.size, entry.checksum)


if __name__ == "__main__":
    asyncio.run(main())

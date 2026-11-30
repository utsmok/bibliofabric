"""Search Dryad datasets, fetch one, and walk its versions and files.

Metadata reads need no credentials. Set DRYAD_CLIENT_ID and
DRYAD_CLIENT_SECRET to also use the download routes.

Run: uv run python packages/bibliofabric/examples/dryad/quickstart.py
"""

import asyncio

from bibliofabric.dryad import DryadClient


async def main() -> None:
    async with DryadClient() as client:
        page = await client.datasets.search(query="climate data", page_size=3)
        print(f"{page.total} datasets match 'climate data'")
        for dataset in page.results:
            print(dataset.identifier, dataset.title)

        # get() accepts a bare DOI, the doi: spelling, or a doi.org /
        # datadryad.org URL; the DOI travels percent-encoded on the wire.
        dataset = await client.datasets.get("10.5061/dryad.7rh4625")
        print(dataset.title, f"(version {dataset.version_number})")
        print("license", dataset.license, "authors", len(dataset.authors))

        doi = dataset.identifier or ""
        versions = await client.datasets.versions(doi)
        print("versions:", [v.version_number for v in versions.results])

        newest = versions.results[-1]
        version_id = newest.id
        if version_id is not None:
            files = await client.versions.files(version_id, page_size=5)
            print(f"{files.total} files in version {version_id}")
            for file in files.results:
                print(file.id, file.path, file.size)


if __name__ == "__main__":
    asyncio.run(main())

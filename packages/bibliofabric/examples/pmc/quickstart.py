"""Core bibliofabric.pmc usage: resolve DOIs, list versions, read a manifest.

Neither host needs credentials. The ID Converter asks for a contact address;
set PMC_EMAIL (or PMC_MAILTO) to send one.

Run: uv run python packages/bibliofabric/examples/pmc/quickstart.py
"""

import asyncio

from bibliofabric.pmc import PmcClient

# Two of these are in PMC; the third is not (it is a DataCite DOI).
DOIS = [
    "10.1371/journal.pone.0000308",
    "10.1136/archdischild-2015-309789",
    "10.5281/zenodo.1234",
]


async def main() -> None:
    async with PmcClient() as client:
        # The converter takes up to 200 ids of one type per request.
        resolved = await client.articles.batch_get(DOIS, field="doi")
        print(f"{len(resolved)} of {len(DOIS)} DOIs are in PMC")
        for doi, ids in resolved.items():
            print(" ", doi, "->", ids.pmcid, ids.pmid)
        pmcids = [ids.pmcid for ids in resolved.values() if ids.pmcid]
        if not pmcids:
            return
        pmcid = pmcids[0]

        # versions=True lists every version of an article.
        detailed = await client.articles.get(pmcid, versions=True)
        print("versions:", [version.pmcid for version in detailed.versions])

        # The bucket holds the full text of the articles that allow reuse.
        versions = await client.opendata.versions(pmcid)
        print("versions in the Open Data bucket:", versions)
        manifest = await client.opendata.manifest(pmcid)
        print(manifest.versioned_pmcid, manifest.license_code)
        print(" pdf:", manifest.pdf_url)
        print(" media:", len(manifest.media_urls), "files")
        objects = await client.opendata.objects(pmcid)
        print(" objects:", len(objects))


if __name__ == "__main__":
    asyncio.run(main())

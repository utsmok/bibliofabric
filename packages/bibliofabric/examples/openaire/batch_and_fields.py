"""Batch DOI lookups, sparse fetches via select, and one aggregation.

Run with `uv run python packages/bibliofabric/examples/openaire/batch_and_fields.py`.
Anonymous access works for read-only calls; set OPENAIRE_CLIENT_ID and
OPENAIRE_CLIENT_SECRET for the registered-service quota.
"""

import asyncio

from bibliofabric.openaire import OpenAireClient


async def main() -> None:
    async with OpenAireClient() as client:
        # Resolver URLs, casing, and bare DOIs all normalize to one key form;
        # DOIs without a record are absent from the dict.
        found = await client.research_products.batch_get_by_doi(
            [
                "https://doi.org/10.1038/nature12373",
                "10.7717/peerj.4375",
            ]
        )
        for doi, product in sorted(found.items()):
            print(doi, "->", product.main_title)

        # Sparse fetch: only the requested fields come back filled in.
        ids = [product.id for product in found.values()]
        records = await client.research_products.batch_get(
            ids, select=["id", "mainTitle", "type"]
        )
        for record in records.values():
            print(record.type, record.id, record.main_title)

        # Aggregations: facet counts per product type.
        facets = await client.research_products.facets(
            "type", query="graph neural networks", page_size=1
        )
        counts = facets["type"]
        for value, total in sorted(counts.items(), key=lambda item: -item[1]):
            print(f"{value}: {total}")


if __name__ == "__main__":
    asyncio.run(main())

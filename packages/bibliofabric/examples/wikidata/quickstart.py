"""Get one entity, search for items, run one SPARQL query, and iterate hits.

Run: uv run python packages/bibliofabric/examples/wikidata/quickstart.py
"""

import asyncio

from bibliofabric.wikidata import WikidataClient

HOUSE_CATS = """
SELECT ?cat ?catLabel WHERE {
  ?cat wdt:P31 wd:Q146 .
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
}
LIMIT 5
"""


async def main() -> None:
    async with WikidataClient() as client:
        # One entity: Douglas Adams. Only ask for the term fields.
        # (Upstream quirk: Q42 currently answers no English label, so
        # label() can return None; the description answers normally.)
        entity = await client.entities.get("Q42", select=["labels", "descriptions"])
        print(entity.id, entity.label() or "(no en label)", "-", entity.description())

        # Label and alias search.
        page = await client.entities.search(
            query="ada lovelace", entity_type="item", page_size=5
        )
        for hit in page.results:
            print(hit.id, hit.label, "-", hit.description)

        # Bounded iteration over search hits (the API pages by `continue`).
        count = 0
        async for hit in client.entities.iterate(
            query="crispr", entity_type="item", page_size=5, limit=10
        ):
            count += 1
            print("iterated", hit.id, hit.label)
        print(f"iterated {count} search hits")

        # One small SPARQL query on the second-host query service.
        result = await client.sparql.query(HOUSE_CATS)
        for row in result.rows():
            print(row["catLabel"], row["cat"])


if __name__ == "__main__":
    asyncio.run(main())

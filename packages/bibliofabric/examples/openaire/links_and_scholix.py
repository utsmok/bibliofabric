"""Relations between research products: the Graph links route and Scholix.

Run with `uv run python packages/bibliofabric/examples/openaire/links_and_scholix.py`.
Anonymous access works for read-only calls; set OPENAIRE_CLIENT_ID and
OPENAIRE_CLIENT_SECRET for the registered-service quota.
"""

import asyncio

from bibliofabric.openaire import (
    LinksFilters,
    OpenAireClient,
    ScholixFilters,
    relation_inverse,
)

DOI = "10.1038/nature12373"


async def main() -> None:
    async with OpenAireClient() as client:
        # The Graph links route: typed Relation records for one product.
        relations = await client.research_products.search_links(
            LinksFilters(sourcePid=DOI), page_size=5
        )
        print(f"{relations.total} graph relations reported")
        for relation in relations.results:
            if relation.source and relation.target and relation.relType:
                print(relation.relType.name, "|", relation.target.title)

        # The relation vocabulary the links route can produce.
        info = await client.research_products.get_relations_info()
        print(f"{len(info)} relation types defined; Cites <-> IsCitedBy")
        print(relation_inverse("Cites"))

        # The Scholexplorer host serves the same relationships as Scholix
        # records (it is a second API under client.scholix, throttled to
        # one request per second).
        fetched = 0
        async for link in client.scholix.iterate_links(
            ScholixFilters(targetPid=DOI), limit=5
        ):
            source = link.source.title if link.source else "?"
            target = link.target.title if link.target else "?"
            kind = link.relationship_type.name if link.relationship_type else "?"
            print(kind, "|", source, "->", target)
            fetched += 1
        print(f"fetched {fetched} scholix links")


if __name__ == "__main__":
    asyncio.run(main())

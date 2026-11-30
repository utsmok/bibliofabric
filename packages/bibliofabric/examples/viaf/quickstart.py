"""Look up one cluster, search CQL, and ask AutoSuggest for name forms.

Run: uv run python packages/bibliofabric/examples/viaf/quickstart.py

No credentials are needed. The client paces requests at two per second.
"""

import asyncio

from bibliofabric.viaf import ViafClient, cql


async def main() -> None:
    async with ViafClient() as client:
        cluster = await client.clusters.get("102333412")
        print(
            cluster.viaf_id, cluster.name_type, cluster.birth_date, cluster.death_date
        )
        print(cluster.headings[0])

        query = cql("local.personalNames", "all", "tolkien")
        page = await client.clusters.search(query=query, page_size=5)
        print(f"{page.total} clusters for {query!r}")
        for record in page.results:
            print(record.viaf_id, record.headings[:1])

        brief = await client.brief_clusters.search(
            query=cql("local.uniformTitleWorks", "all", "hamlet"), page_size=100
        )
        print(f"{brief.total} brief work clusters for hamlet")

        for hit in await client.suggest.clusters("austen"):
            print(hit.term, hit.viaf_id, hit.source_ids.get("lc"))


if __name__ == "__main__":
    asyncio.run(main())

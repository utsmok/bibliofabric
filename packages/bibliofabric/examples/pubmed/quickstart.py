"""Search PubMed, read one summary and one full record, and follow a PMC link.

Run: uv run python packages/bibliofabric/examples/pubmed/quickstart.py
"""

import asyncio

from bibliofabric.pubmed import PubmedClient


async def main() -> None:
    async with PubmedClient() as client:
        # One uid search. The client paces itself at 3 requests per second
        # (the NCBI keyless limit); set PUBMED_API_KEY to raise it to 10.
        page = await client.ids.search(query="CRISPR review", page_size=5)
        print("total hits:", page.total)
        print("uids:", [record.uid for record in page.results])

        uid = page.results[0].uid

        # The document summary of one uid: cheap metadata.
        summary = await client.summaries.get(uid)
        print(summary.title, f"({summary.pubdate})")
        print("doi:", summary.doi)

        # The full record: one PubMed article with journal, authors,
        # abstract, and MeSH headings.
        record = await client.records.get(uid)
        citation = record.medline_citation
        article = citation.article if citation else None
        if article is not None:
            print("authors:", len(article.authors or []))
            if article.abstract_sections:
                print(
                    "abstract:", (article.abstract_sections[0].text or "")[:80], "..."
                )

        # Where else does this record live? PMC deposits and reference
        # lists come back as link sets.
        link_sets = await client.links.related([uid], db_to="pmc")
        for link_set in link_sets:
            for links in link_set.linksetdbs or []:
                print(links.linkname, (links.links or [])[:3])

        # A bounded harvest of full records for a query.
        async for harvested in client.records.iterate(
            query="lactose intolerance", page_size=40, limit=10
        ):
            print("iterated", harvested.pmid)


if __name__ == "__main__":
    asyncio.run(main())

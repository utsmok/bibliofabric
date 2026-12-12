"""Core bibliofabric.yiigle usage: search Yiigle medical journals.

Yiigle needs no credentials. Search words are ANDed across title,
abstract, and keywords; Boolean groups are reduced to their first term.

Run: uv run python packages/bibliofabric/examples/yiigle/quickstart.py
"""

import asyncio

from bibliofabric.yiigle import YiigleClient, search_terms


async def main() -> None:
    async with YiigleClient() as client:
        query = "(基层 OR 社区) 慢性病管理"
        print("words sent to Yiigle:", search_terms(query))
        page = await client.works.search(query=query, page_size=5)
        print(page.total, "articles; first page:")
        for article in page.results:
            print(" ", article.pub_year, article.title, f"[{article.journal}]")

        facets = await client.works.facets(query)
        for doc_type, count in sorted(
            facets.get("docType_terms", {}).items(), key=lambda kv: -kv[1]
        )[:5]:
            print(" ", doc_type, count)

        first = page.results[0]
        print("landing page:", first.landing_url, "| DOI:", first.doi)


if __name__ == "__main__":
    asyncio.run(main())

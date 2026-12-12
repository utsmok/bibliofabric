"""Core bibliofabric.wanfang usage: PQ search and document details.

Wanfang requires an AppKey from the open platform (https://ai.wfdata.com):
subscribe to the API, then export WANFANG_API_KEY before running.

Run: WANFANG_API_KEY=... uv run python packages/bibliofabric/examples/wanfang/quickstart.py
"""

import asyncio
import os

from bibliofabric.wanfang import WanfangClient


async def main() -> None:
    api_key = os.environ.get("WANFANG_API_KEY")
    if not api_key:
        raise SystemExit("Set WANFANG_API_KEY to run this example.")

    async with WanfangClient(api_key=api_key) as client:
        page = await client.works.search(
            query="数字治理 AND 乡村振兴", sort="CitedCount:desc", page_size=5
        )
        print(page.total, "records; five most cited:")
        for work in page.results:
            print(
                " ",
                work.year,
                work.title,
                f"[{work.venue}]",
                "cited:",
                work.cited_by_count,
            )

        count = await client.works.count(query="标题:数字治理 AND 年份:[2020 TO 2024]")
        print("标题:数字治理 (2020-2024):", count)

        filters = {"Type": "(Periodical OR Thesis)"}
        first = await client.works.search(
            query="数字治理", filters=filters, select=["Id", "Title"], page_size=1
        )
        if first.results:
            work = await client.works.get(first.results[0].id)
            print("detail:", work.title, "|", work.url)


if __name__ == "__main__":
    asyncio.run(main())

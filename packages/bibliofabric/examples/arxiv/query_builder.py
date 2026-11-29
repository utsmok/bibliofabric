"""Build a search query from clauses instead of hand-written syntax.

Run: uv run python packages/bibliofabric/examples/arxiv/query_builder.py

clause() writes one ``prefix:value`` field (quoting phrases for you),
date_range() writes the 12-digit stamp range, and combine() joins clauses
with AND, OR, or ANDNOT. The script counts matching papers, takes the
newest one with first(), and collects the five newest with collect().
"""

import asyncio
from datetime import UTC, datetime, timedelta

from bibliofabric.arxiv import ArxivClient, clause, combine, date_range


async def main() -> None:
    now = datetime.now(tz=UTC)
    query = combine(
        clause("cat", "cs.CL"),
        date_range("submittedDate", start=now - timedelta(days=30), end=now),
        operator="AND",
    )
    print("search_query:", query)

    async with ArxivClient() as client:
        total = await client.query.count(query)
        print(f"{total} cs.CL submissions in the last 30 days")

        newest = await client.query.first(
            query, sort_by="submittedDate", sort_order="descending"
        )
        if newest and newest.title:
            print("newest:", newest.versioned_id, newest.title)

        records = await client.query.collect(
            query, sort_by="submittedDate", sort_order="descending", limit=5
        )
        for record in records:
            print(record.versioned_id, record.published, (record.title or "")[:60])


if __name__ == "__main__":
    asyncio.run(main())

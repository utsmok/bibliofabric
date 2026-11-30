"""Search NSF awards, fetch one record, and list search facets.

Run: uv run python packages/bibliofabric/examples/nsfawards/quickstart.py
"""

import asyncio

from bibliofabric.nsfawards import NsfAwardsClient


async def main() -> None:
    async with NsfAwardsClient() as client:
        # One award record by award number.
        award = await client.awards.get("1052893")
        print(award.title)
        print(award.awardee_name, award.awardee_state_code)
        print("estimated total:", award.estimated_total_amt)

        # A filtered search: awards that mention robotics.
        page = await client.awards.search(query="robotics", page_size=5)
        print(f"total reported: {page.total} (broad queries are capped at 10,000)")
        for record in page.results:
            print(record.id, record.awardee_name, "-", record.title)

        # Facet buckets for the same query: country and directorate counts.
        refine = await client.awards.refine(query="robotics")
        for field, buckets in refine.items():
            top = [(bucket.key, bucket.doc_count) for bucket in buckets[:3]]
            print(field, top)

        # The fixed vocabularies behind the search filters.
        instruments = await client.lookups.instruments()
        print("transaction types:", len(instruments))
        districts = await client.lookups.congressional_districts("MT")
        print("Montana districts:", districts)

        # Count and iterate within the 10,000-record window.
        total = await client.awards.count(query="robotics")
        print("count:", total)
        async for record in client.awards.iterate(query="robotics", limit=12):
            print("iterated", record.id)


if __name__ == "__main__":
    asyncio.run(main())

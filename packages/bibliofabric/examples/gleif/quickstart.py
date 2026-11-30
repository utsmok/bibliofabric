"""GLEIF quick start: search LEI records and walk relationships."""

import asyncio

from bibliofabric.gleif import GleifClient, LeiRecordFilters


async def main() -> None:
    async with GleifClient() as client:
        record = await client.lei_records.get("529900IYQRX2JSSIZA36")
        print(record.lei, "-", record.legal_name, f"({record.country})")

        page = await client.lei_records.search(
            LeiRecordFilters(
                country="DE", registration_status="ISSUED", fulltext="bank"
            ),
            page_size=5,
        )
        print(f"{page.total} German bank records")
        for hit in page.results:
            print(" ", hit.lei, "-", hit.legal_name)

        parent = await client.lei_records.ultimate_parent("549300O2RJD085G2U755")
        print("ultimate parent:", parent.legal_name if parent else None)

        children = await client.lei_records.ultimate_children(
            "529900IYQRX2JSSIZA36", limit=5
        )
        print("first children:", [child.lei for child in children])

        async for hit in client.lei_records.iterate(
            LeiRecordFilters(country="LI"), limit=3
        ):
            print("iterated", hit.lei)


if __name__ == "__main__":
    asyncio.run(main())

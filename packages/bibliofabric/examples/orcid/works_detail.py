"""Work with the works section: summaries, bulk details, and employments.

The works section holds grouped summaries. ``put_codes()`` collects their
ids, ``works_bulk()`` fetches full work records in batches of up to 100,
and ``work()`` fetches one. A record without a section answers ``None``.

Run: uv run python packages/bibliofabric/examples/orcid/works_detail.py
"""

import asyncio

from bibliofabric.orcid import OrcidClient

RECORD = "0000-0002-1694-233X"


async def main() -> None:
    async with OrcidClient() as client:
        works = await client.activities.works(RECORD)
        if works is None:
            print("the record has no works section")
            return
        codes = works.put_codes()
        print(f"{len(codes)} works in the section")

        first = works.group[0].work_summary[0]
        print("first summary:", first.title.text if first.title else None)

        full = await client.activities.works_bulk(RECORD, codes[:10])
        print(f"{len(full)} full works fetched in bulk:")
        for work in full:
            date = work.publication_date.iso() if work.publication_date else "?"
            print(" ", date, work.type, "-", work.title.text if work.title else None)

        if full:
            one = await client.activities.work(RECORD, full[0].put_code or codes[0])
            print("single fetch:", one.title.text if one.title else None)

        employments = await client.activities.employments(RECORD)
        if employments is not None:
            for group in employments.affiliation_group:
                for summary in group.summaries:
                    payload = next(iter(summary.values()), {})
                    role = payload.get("role-title")
                    org = payload.get("organization") or {}
                    year = (payload.get("start-date") or {}).get("year") or {}
                    print(
                        "employment:",
                        role,
                        "at",
                        org.get("name"),
                        f"(from {year.get('value')})",
                    )


if __name__ == "__main__":
    asyncio.run(main())

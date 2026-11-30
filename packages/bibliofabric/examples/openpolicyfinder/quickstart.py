"""Look up one journal, search publisher policies, and list repositories.

Every Open Policy Finder route needs an API key. Put it in a ``.env`` file
in the repository root or export ``OPENPOLICYFINDER_API_KEY``.

Run: uv run python packages/bibliofabric/examples/openpolicyfinder/quickstart.py
"""

import asyncio

from bibliofabric.openpolicyfinder import OpenPolicyFinderClient, RepositoryFilters


async def main() -> None:
    async with OpenPolicyFinderClient() as client:
        # get() takes the numeric id or, for journals, an ISSN.
        journal = await client.journals.get("1097-0142")
        print(journal.title[0].title, [entry.issn for entry in journal.issns])
        for summary in journal.publisher_policy:
            print("policy", summary.internal_moniker)

        page = await client.policies.search(
            filters={"internal_moniker_word": "subscription"},
            sort="name,-id",
            page_size=5,
        )
        print(f"{page.total} publisher policies match")
        for record in page.results:
            print(record.id, record.internal_moniker)

        page = await client.repositories.search(
            RepositoryFilters(name_word="warwick"), page_size=5
        )
        for record in page.results:
            print(
                record.name[0].name, record.software.name if record.software else None
            )

        total = await client.funders.count()
        print(total, "funder records in the directory")


if __name__ == "__main__":
    asyncio.run(main())

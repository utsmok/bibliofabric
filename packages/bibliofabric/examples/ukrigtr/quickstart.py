"""Search Gateway to Research projects and read one project's fund and people.

The GTR-2 API this script reads was retired by UKRI in December 2026 and
answers 410, so the run demonstrates `RetiredApiError`; the working surface
is `client.v3` (see v3_quickstart.py).

Run: uv run python packages/bibliofabric/examples/ukrigtr/quickstart.py
"""

import asyncio

from bibliofabric.ukrigtr import UkriGtrClient


async def main() -> None:
    async with UkriGtrClient() as client:
        # A small project search. The API sorts by relevance by default.
        page = await client.projects.search(query="graphene", page_size=10)
        print("projects mentioning graphene:", page.total)
        project = page.results[0]
        assert project.id is not None
        print(project.title, f"({project.lead_funder}, {project.status})")
        grant_references = project.identifiers.identifier if project.identifiers else []
        for reference in grant_references:
            print("grant reference:", reference.value)

        # The fund carries the value and dates of a project.
        funds = await client.projects.funds(project.id)
        for fund in funds.results:
            value = fund.value_pounds
            print(
                "fund:",
                f"{value.amount} {value.currency_code}" if value else "unknown",
                fund.category,
            )

        # The people on the project, with their linked organisation.
        people = await client.projects.persons(project.id)
        for person in people.results:
            print("person:", person.first_name, person.surname)


if __name__ == "__main__":
    asyncio.run(main())

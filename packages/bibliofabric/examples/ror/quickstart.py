"""Core bibliofabric.ror usage: get one organization, search, bounded iteration.

The ROR API needs no credentials.

Run: uv run python packages/bibliofabric/examples/ror/quickstart.py
"""

import asyncio

from bibliofabric.ror import OrganizationFilters, RorClient


async def main() -> None:
    async with RorClient() as client:
        # get accepts the bare id, https://ror.org/<id>, or ror.org/<id>.
        organization = await client.organizations.get("https://ror.org/006hf6230")
        print(organization.id, organization.display_name)

        page = await client.organizations.search(
            OrganizationFilters(country_country_code="NL", types="education"),
            query="twente",
        )
        for organization in page.results:
            print(organization.id, organization.display_name, organization.types)

        async for organization in client.organizations.iterate(
            {"types": "funder"}, limit=5
        ):
            print("iterated", organization.id, organization.display_name)


if __name__ == "__main__":
    asyncio.run(main())

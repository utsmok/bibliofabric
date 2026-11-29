"""Affiliation matching and identifier lookup with bibliofabric.ror.

``match_affiliation`` sends a free-text affiliation string to ROR's matcher;
``find_by_funder_doi`` and ``find_by_external_id`` search records by Crossref
FundRef, ISNI, GRID, or Wikidata ids.

Run: uv run python packages/bibliofabric/examples/ror/affiliation_matching.py
"""

import asyncio

from bibliofabric.ror import RorClient


async def main() -> None:
    async with RorClient() as client:
        for affiliation in (
            "Univ. of Twente, Enschede, Netherlands",
            "MIT Department of Physics",
        ):
            matches = await client.organizations.match_affiliation(affiliation)
            chosen = next(
                (match for match in matches if match.chosen),
                matches[0] if matches else None,
            )
            if chosen is None or chosen.organization is None:
                print(f"{affiliation!r}: no match")
                continue
            print(
                f"{affiliation!r} ->",
                chosen.organization.id,
                chosen.organization.display_name,
                f"score={chosen.score}",
            )

        # A Crossref Funder Registry DOI finds the ROR record of the funder.
        for organization in await client.organizations.find_by_funder_doi(
            "10.13039/100000001"
        ):
            print("funder", organization.id, organization.display_name)


if __name__ == "__main__":
    asyncio.run(main())

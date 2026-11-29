"""Find the Wikidata item for a DOI or an ORCID iD, then read its claims.

Run: uv run python packages/bibliofabric/examples/wikidata/external_ids.py
"""

import asyncio

from bibliofabric.wikidata import WikidataClient, normalize_wikidata_id

LOOKUPS = [
    ("DOI", "10.1038/D41586-020-03402-1", "P356"),
    ("ORCID iD", "0000-0002-9079-593X", "P496"),
]


def lookup_query(value: str, property_id: str) -> str:
    """Return the SPARQL for "which item carries this external id?"."""
    return f"""
    SELECT ?item WHERE {{ ?item wdt:{property_id} "{value}" . }} LIMIT 1
    """


async def main() -> None:
    async with WikidataClient() as client:
        # External ids live on statement properties: P356 (DOI),
        # P496 (ORCID iD). Only SPARQL answers "which item has this id?".
        for label, value, property_id in LOOKUPS:
            result = await client.sparql.query(lookup_query(value, property_id))
            rows = result.rows()
            if not rows:
                print(f"no Wikidata item carries {label} {value}")
                continue
            # The ?item binding is an entity URI; normalize it to Q form.
            entity_id = normalize_wikidata_id(rows[0]["item"])
            print(f"{label} {value} -> {entity_id}")

            # Fetch the item and read its instance-of (P31) claims.
            entity = await client.entities.get(entity_id, select=["claims"])
            for claim in entity.claims.get("P31", []):
                datavalue = claim.mainsnak.datavalue
                if datavalue is not None:
                    print("  instance of:", datavalue.value.get("id"))


if __name__ == "__main__":
    asyncio.run(main())

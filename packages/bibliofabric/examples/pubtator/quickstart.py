"""Search annotated publications, read entity annotations, and follow relations.

Run: uv run python packages/bibliofabric/examples/pubtator/quickstart.py
"""

import asyncio

from bibliofabric.pubtator import PubtatorClient


async def main() -> None:
    async with PubtatorClient() as client:
        # The API needs no key; the client paces itself at 3 requests per
        # second, the upstream limit.
        page = await client.documents.search(query="alzheimer biomarker", page=1)
        print("total hits:", page.total)
        for hit in page.results[:3]:
            print(" ", hit.pmid, (hit.title or "")[:60])
        print("journal facets:", page.meta["facets"]["facet_fields"].get("journal"))

        # Resolve a mention string to the normalized entity key.
        matches = await client.entities.autocomplete("braf", concept="gene", limit=3)
        braf = matches[0].id if matches else None
        print("entity keys:", [match.id for match in matches])

        # Search with the entity key and list its relations.
        if braf:
            page = await client.documents.search(query=braf)
            print(f"papers mentioning {braf}:", page.total)
            relations = await client.relations.related(braf, target="@DISEASE_Melanoma")
            for relation in relations:
                print(" ", relation.type, relation.publications, "publications")

        # The text-mined annotations of one abstract and, where PMC has the
        # full text, of the whole article.
        document = await client.export.get("36092303")
        for passage in document.passages:
            named = [
                annotation.infons.name
                for annotation in passage.annotations
                if annotation.infons is not None and annotation.infons.name
            ]
            print(passage.infons.get("type"), ":", named)

        full = await client.export.get("36092303", full=True)
        print("full text passages:", len(full.passages))
        print("document relations:", len(full.relations))

        # The plaintext formats, for tools that read the PubTator format or
        # BioC XML directly.
        text = await client.export.raw([36092303])
        print("pubtator format lines:", len(text.splitlines()))


if __name__ == "__main__":
    asyncio.run(main())

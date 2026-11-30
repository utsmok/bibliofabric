"""Fetch a title by ISSN, a journal history, accesses, and the taxonomy.

Run: uv run python packages/bibliofabric/examples/mirabel/quickstart.py
"""

import asyncio

from bibliofabric.mirabel import AccesRevueFilters, MirabelClient, TitreFilters


async def main() -> None:
    async with MirabelClient() as client:
        titre = await client.titres.first(TitreFilters(issn="1660-7880"))
        if titre is None:
            raise SystemExit("no title matches ISSN 1660-7880")
        print(titre.full_title, "-", ", ".join(titre.editeurs))

        revue = await client.revues.get(titre.revueid or 0)
        print("journal", revue.id, "holds", len(revue.titres), "titles")

        detail = await client.editeurs.get(64)
        print(
            detail.editeur.full_name,
            "publishes",
            len(detail.relations_titres),
            "titles",
        )

        acces = await client.acces.by_revue(AccesRevueFilters(issn="1169-1018"))
        for row in acces[:3]:
            print(
                "access:", row.ressource, row.contenu, row.datedebut, "-", row.datefin
            )

        page = await client.themes.search()
        print(len(page.results), "theme nodes in the taxonomy")


if __name__ == "__main__":
    asyncio.run(main())

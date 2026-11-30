"""The same calls as quickstart.py with the sync client.

Run: uv run python packages/bibliofabric/examples/mirabel/sync_quickstart.py
"""

from bibliofabric.mirabel import MirabelSyncClient, TitreFilters

with MirabelSyncClient() as client:
    titre = client.titres.first(TitreFilters(issn="1660-7880"))
    if titre is None:
        raise SystemExit("no title matches ISSN 1660-7880")
    print(titre.full_title, "-", ", ".join(titre.editeurs))

    revue = client.revues.get(titre.revueid or 0)
    print("journal", revue.id, "holds", len(revue.titres), "titles")

    page = client.titres.search(TitreFilters(titre="monde%"))
    print(len(page.results), "titles on the first window")

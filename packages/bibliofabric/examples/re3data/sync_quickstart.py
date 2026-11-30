"""The same calls as quickstart.py with the sync client."""

from bibliofabric.re3data import Re3dataSyncClient

with Re3dataSyncClient() as client:
    page = client.repositories.search(query="WDCC")
    print(f"{len(page.results)} repositories match 'WDCC'")
    first = page.results[0]
    repository = client.repository.get(first.id)
    print(repository.name, repository.repository_url)

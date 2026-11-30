"""Harvest full PubMed records with the sync client.

Run: uv run python packages/bibliofabric/examples/pubmed/records_sync.py
"""

from bibliofabric.pubmed import PubmedSyncClient

with PubmedSyncClient() as client:
    total = client.records.count(query="dog dna")
    print("records matching 'dog dna':", total)

    records = client.records.collect(query="dog dna", page_size=20, limit=40)
    print("collected:", len(records))
    for record in records[:5]:
        article = record.medline_citation.article if record.medline_citation else None
        authors = article.authors or [] if article else []
        first = authors[0].last_name if authors else "?"
        print(record.pmid, record.doi, first)

    info = client.info.database("pubmed")
    print("pubmed build:", info.dbbuild, "records:", info.count)

    databases = client.info.databases()
    print("databases:", len(databases), "pubmed listed:", "pubmed" in databases)

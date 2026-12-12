---
title: "PubTator 3"
---

# PubTator 3

The PubTator 3 client (`bibliofabric.pubtator`) reads the
[NCBI PubTator 3 API](https://www.ncbi.nlm.nih.gov/research/pubtator3-api):
the text-mined entity annotations (genes, chemicals, diseases, variants,
species, and cell lines) that NCBI computes for PubMed abstracts and PMC
full text, with database normalization (NCBI Gene, MeSH, taxonomy, LitVar),
entity autocomplete, publication search over the annotated corpus, and
typed relations between entities. Calls return typed Pydantic models
through an async client and a generated sync twin.

PubTator 3 covers biomedicine. Annotations exist for PubMed records only,
and the corpus of the search route holds the records NCBI has processed.

## Credentials

The API needs no credentials and no key. Upstream asks callers to stay at 3
requests per second and to serialize their calls; the client paces itself
to that limit by default. Tune it with `PUBTATOR_MAX_REQUESTS_PER_SECOND`
and `PUBTATOR_MAX_CONCURRENCY`; see the [settings guide](../guide/settings.md).
For bulk annotation dumps, use the NCBI FTP site
(`ftp.ncbi.nlm.nih.gov/pub/lu/PubTator3/`) instead of the API.

## Quick start

```python
import asyncio

from bibliofabric.pubtator import PubtatorClient


async def main() -> None:
    async with PubtatorClient() as client:
        # Resolve a mention to its normalized entity key.
        matches = await client.entities.autocomplete("remdesivir", limit=3)
        key = matches[0].id if matches else None
        print(key)  # @CHEMICAL_remdesivir

        # Search the annotated corpus with the key.
        page = await client.documents.search(query="@CHEMICAL_remdesivir")
        print(page.total, page.results[0].title)

        # The annotations of one abstract.
        document = await client.export.get("36092303")
        for passage in document.passages:
            for annotation in passage.annotations:
                print(
                    annotation.infons.type,
                    annotation.text,
                    annotation.infons.normalized_id,
                )

        # Where PMC has the full text, `full=True` returns every section.
        full = await client.export.get("36092303", full=True)
        print(len(full.passages), "passages")


asyncio.run(main())
```

## Sync quick start

```python
from bibliofabric.pubtator import PubtatorSyncClient

with PubtatorSyncClient() as client:
    document = client.export.get("36092303")
    print(document.id, len(document.passages))
```

## What each resource covers

| Resource | Route | Use |
|---|---|---|
| `client.documents` | `/search/` | Search annotated publications by text, entity key, boolean combination, or relation query. |
| `client.export` | `/publications/export/biocjson` | BioC JSON annotations by PMID, parsed into models. |
| `client.export.raw` | `/publications/export/pubtator`, `/publications/export/biocxml` | The same annotations as PubTator plaintext or BioC XML, returned as a string. |
| `client.entities` | `/entity/autocomplete/` | Resolve a mention string to `@TYPE_name` entity keys. |
| `client.relations` | `/relations` | Typed relations between two entities, with publication counts. |

## Reading the BioC JSON

A BioC document holds passages (title, abstract, or one full-text section),
and each passage carries annotations with their text spans and normalized
entities. Document-level `relations` pair two entities with a relation type
and a score. Full text arrives as many passages of type `paragraph`,
`fig_caption`, `table`, and `ref`, among others.

```python
document = await client.export.get("36092303", full=True)
for relation in document.relations:
    infons = relation.infons
    if infons is None:
        continue
    print(infons.type, infons.role1.name, "->", infons.role2.name)
```

The `concepts` filter of the export route is ignored upstream (see
[upstream quirks](upstream-quirks.md)); filter the parsed annotations
instead:

```python
genes = [
    annotation
    for passage in document.passages
    for annotation in passage.annotations
    if annotation.infons is not None and annotation.infons.type == "Gene"
]
```

---
title: "OpenCitations"
---

# OpenCitations

The OpenCitations client (`bibliofabric.opencitations`) is a Python client for the [OpenCitations Index API v2](https://opencitations.net/index/api/v2) and the [Meta API v1](https://opencitations.net/meta/api/v1), plus the SPARQL endpoint of each dataset. The Index API records who cites whom; the Meta API holds the bibliographic metadata behind those citations. Every call returns typed Pydantic models, and the client validates the prefixed identifiers before a request is sent. It ships an async client and a generated sync twin with the same API. Install follows the [setup guide](../guide/setup.md).

## Credentials

The APIs need no credentials. The optional OpenCitations Access Token is free, changes no rate limit, and the client sends none.

## Quick start

```python
import asyncio

from bibliofabric.opencitations import OpenCitationsClient


async def main():
    async with OpenCitationsClient() as client:
        citations = await client.index.citations("doi:10.1108/jd-12-2013-0166")
        print(len(citations), citations[0].oci)

        count = await client.index.citation_count("doi:10.1108/jd-12-2013-0166")
        print("incoming citations:", count)

        records = await client.meta.metadata("doi:10.1038/nature12373")
        print(records[0].title, records[0].pub_date)


asyncio.run(main())
```

A bare DOI works; the client adds the `doi:` prefix. Every operation returns the complete result, because neither API pages. The script prints:

```text
57 06012708740-06180334099
incoming citations: 57
Nanometre-scale Thermometry In A Living Cell 2013-07-31
```

## Sync quick start

`OpenCitationsSyncClient` is generated from the async source and takes the same calls without `async`:

```python
from bibliofabric.opencitations import OpenCitationsSyncClient

with OpenCitationsSyncClient() as client:
    references = client.index.references("10.7717/peerj-cs.421")
    print(len(references), references[0].oci)

    citation = client.index.citation("oci:06101801781-06180334099")
    print(citation.oci, citation.creation)

    authored = client.meta.by_author("0000-0002-8420-0696")
    print(len(authored), authored[0].title)
```

```text
37 06101801781-06101802023
06101801781-06180334099 2021-03-10
17 Representing Provenance And Track Changes Of Cultural Heritage Metadata In RDF: A Survey Of Existing Approaches
```

When to use which client is covered in [async or sync](../guide/async-sync.md).

## What the client offers

Neither API pages, so the resources carry one method per upstream operation instead of the common `get`/`search` family.

| Attribute | Returns | Methods |
|---|---|---|
| `client.index` | `Citation` rows, `int` counts | `citations()`, `references()`, `citation(oci)`, `citation_count()`, `reference_count()`, `venue_citation_count()`, `sparql()`, `sparql_text()` |
| `client.meta` | `MetadataRecord` rows | `metadata(ids)`, `by_author()`, `by_editor()`, `sparql()`, `sparql_text()` |

Row operations accept `require`, `filters`, `sort`, and `output_format="csv"`. `metadata()` takes a list of identifiers and packs them into one request. An unknown identifier is not an error: row operations return `[]`, the count methods return `0`, and `citation()` returns `None`.

## Examples

Runnable scripts live in
[packages/bibliofabric/examples/opencitations](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/opencitations):

- [`quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/opencitations/quickstart.py) fetches citations, the citation count, and Meta metadata for one DOI.
- [`sparql.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/opencitations/sparql.py) runs a SELECT against the Index dataset and a CONSTRUCT against the Meta dataset.
- [`sync_quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/opencitations/sync_quickstart.py) does references, one citation by OCI, and an author lookup with the sync twin.

## Next

- [Index API](index-api.md): citations, references, counts, and SPARQL.
- [Meta API](meta-api.md): metadata, authors, editors, and multi-id requests.
- [Upstream quirks](upstream-quirks.md): what the live APIs answer that their documentation does not say.
- The [API reference](reference.md), generated from the source.

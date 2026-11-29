# bibliofabric.opencitations

The OpenCitations client (`bibliofabric.opencitations`) is a Python client for the [OpenCitations Index API v2](https://opencitations.net/index/api/v2), the [OpenCitations Meta API v1](https://opencitations.net/meta/api/v1), and the SPARQL endpoint of each dataset. It types the citation rows, the count rows, and the bibliographic metadata with Pydantic models, parses the multi-identifier strings into `(scheme, value)` pairs, validates the prefixed identifiers before a request is sent, and reads the CSV representation into the same models. It ships an async client and a generated sync twin with the same API. The APIs need no credentials.

## Install

```bash
uv add bibliofabric
```

The OpenCitations client ships in bibliofabric 0.9.0 and newer. Requires Python 3.12 or newer.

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

        records = await client.meta.metadata("doi:10.1007/978-1-4020-9632-7")
        print(records[0].title, records[0].pub_date)

        result = await client.index.sparql(
            "SELECT ?ci ?cited WHERE { "
            "?ci <http://purl.org/spar/cito/hasCitedEntity> ?cited } LIMIT 3"
        )
        for row in result.rows():
            print(row["ci"], row["cited"])


asyncio.run(main())
```

`client.index` exposes the six Index operations (`citation()`, `citations()`, `references()`, `citation_count()`, `reference_count()`, `venue_citation_count()`) and the Index SPARQL endpoint (`sparql()` and `sparql_text()`). `client.meta` exposes the three Meta operations (`metadata()`, `author()`, `editor()`) and the Meta SPARQL endpoint. Every operation answers with the complete result; neither API pages.

## Sync usage

`OpenCitationsSyncClient` is generated from the async source and behaves the same. The sync client uses plain `httpx.Client` and never starts or touches an event loop, so it works in scripts, in Jupyter, in threads, and when called from inside a running event loop.

```python
from bibliofabric.opencitations import OpenCitationsSyncClient

with OpenCitationsSyncClient() as client:
    for record in client.meta.author("orcid:0000-0002-8420-0696"):
        print(record.pub_date, record.title)
```

## Settings

`OpenCitationsSettings` loads from environment variables prefixed with `OPENCITATIONS_` and from a `.env` file in the working directory. `OPENCITATIONS_MAX_REQUESTS_PER_SECOND` (default 3, matching the documented limit of 180 requests per minute per IP address) and `OPENCITATIONS_MAX_CONCURRENCY` (default 3) set the request pace. The shared fields of `bibliofabric.config.BaseApiSettings` also apply, such as `OPENCITATIONS_TIMEOUT`, `OPENCITATIONS_MAX_RETRIES`, `OPENCITATIONS_MAX_RETRY_WAIT`, and `OPENCITATIONS_USER_AGENT`.

## Where to go next

- [Index API](index-api.md) covers citations, references, counts, the row-shaping parameters, and the SPARQL endpoints of both datasets.
- [Meta API](meta-api.md) covers metadata, authors, editors, and multi-id requests.
- [Upstream quirks](upstream-quirks.md) lists what the live APIs do differently from their documentation, with the dates each fact was verified.
- Runnable scripts live in [examples/opencitations](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/opencitations): a quickstart for the async client, the same with the sync twin, and SPARQL queries against both datasets.
- The [API reference](reference.md) is generated from the source.

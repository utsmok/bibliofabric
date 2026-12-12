---
title: "iCite"
---

# iCite

The iCite client (`bibliofabric.icite`) reads the
[NIH iCite API](https://icite.od.nih.gov/api): PubMed records with their
citation metrics, among them the Relative Citation Ratio, the Approximate
Potential to Translate, the NIH percentile, and the lists of citing and
cited PMIDs. Calls return typed Pydantic models through an async client and
a generated sync twin.

iCite covers biomedicine only. Its data comes from PubMed, so it indexes
nothing outside PubMed, and its metrics are calibrated on biomedical
literature.

## Credentials

The API needs no credentials. The client paces itself to 2 requests per
second with 3 concurrent requests, because NIH publishes no rate limit and
the API sends no rate-limit headers. Tune both with
`ICITE_MAX_REQUESTS_PER_SECOND` and `ICITE_MAX_CONCURRENCY`; see the
[settings guide](../guide/settings.md). The constructor also takes a
keyword-only `mailto=` contact address; it overrides `ICITE_MAILTO` and
appears in the `User-Agent` the client sends.

## Quick start

```python
import asyncio

from bibliofabric.icite import ICiteClient


async def main() -> None:
    async with ICiteClient() as client:
        publication = await client.pubs.get("22897185")
        print(publication.title, publication.relative_citation_ratio)

        result = await client.pubs.batch_get_by_pmid(["22897185", "28895972"])
        for pmid, record in sorted(result.items()):
            print(pmid, record.citation_count)


asyncio.run(main())
```

```text
Peer supporters for cardiac patients with diabetes: a randomized controlled trial. 1.4183474152700761
22897185 29
28895972 13
```

## Sync quick start

```python
from bibliofabric.icite import ICiteSyncClient

with ICiteSyncClient() as client:
    publication = client.pubs.get("22897185")
    print(publication.title, publication.relative_citation_ratio)
```

```text
Peer supporters for cardiac patients with diabetes: a randomized controlled trial. 1.4183474152700761
```

Use the sync client in scripts, notebooks, or threads; it never starts or
touches an event loop. See
[async and sync clients](../guide/async-sync.md) for when each fits.
Both variants take the same parameters and raise the same errors.

## What the client offers

| Attribute | Returns | Methods | `get()` accepts |
|---|---|---|---|
| `pubs` | `Publication` records with citation metrics | `get()`, `batch_get_by_pmid()`, `batch_get(field="pmid")`, `exists()` | bare PMID (`22897185`) or the `pubmed.ncbi.nlm.nih.gov` URL form |

There is no search. iCite fetches publications by PMID and nothing else;
the list operations (`search`, `iterate`, `collect`, `first`, `count`)
raise `ConfigurationError` without a request. `batch_get_by_pmid()` chunks
its ids to 300 per request, because the gateway rejects longer request
lines with 413. PMIDs that iCite does not know are absent from the batch
result; `get()` raises `NotFoundError` for them.

## Models

`Publication` carries the record fields with the wire names iCite uses:
`relative_citation_ratio`, `apt`, `nih_percentile`, `citation_count`,
`cited_by`, `references`, `citedByPmidsByYear`, and the topic proportions
`animal`, `human`, and `molecular_cellular`. Every field is optional,
because iCite omits the author list for records it cannot parse and
answers `null` for metrics without input. The `authors` entries are
`Author` models with `firstName`, `lastName`, and `fullName`; collective
authors carry only `fullName`.

Records also feed the export writers: `as_record()` maps a `Publication`
to the shared `ExportRecord` with title, authors, year, journal
abbreviation, DOI, PMID, reference PMIDs, and the citation count, so
`to_bibtex()`, `to_ris()`, and the other writers accept iCite records
directly.

## Next

- [Publications](pubs.md): records, batch fetches, and metrics.
- [Upstream quirks](upstream-quirks.md): behavior of the live API that
  shapes the client.
- [API reference](reference.md): mkdocstrings pages.

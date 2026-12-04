---
title: "Zenodo: OAI-PMH"
---

# OAI-PMH

`client.oai` wraps Zenodo's OAI-PMH 2.0 endpoint at `https://zenodo.org/oai2d`. The REST API cannot list the whole repository by date or set; the OAI endpoint can. The harvester (`OaiPmhResource` in `bibliofabric._async.oai`) and its answer models (`bibliofabric.oai`) are shared across clients; how the constructor, the models, and the resumption token walk work is covered on the [core OAI-PMH page](../../bibliofabric/oai.md). This page keeps the Zenodo facts. Later blocks reuse the `client` created here.

```python
import asyncio

from bibliofabric.zenodo import ZenodoClient

client = ZenodoClient()

answer = await client.oai.identify()
print(answer.identify.repository_name)
```

```text
Zenodo
```

## List the metadata formats

`list_metadata_formats()` returns the prefixes the repository offers:

```python
for item in (await client.oai.list_metadata_formats()).formats:
    print(item.metadata_prefix, item.metadata_namespace)
```

```text
marcxml https://www.loc.gov/standards/marcxml/
oai_dc http://www.openarchives.org/OAI/2.0/oai_dc/
dcat https://www.w3.org/ns/dcat
marc21 https://www.loc.gov/standards/marcxml/
datacite http://datacite.org/schema/kernel-4
oai_datacite http://schema.datacite.org/oai/oai-1.1/
datacite4 http://datacite.org/schema/kernel-4
oai_datacite4 http://schema.datacite.org/oai/oai-1.1/
```

## Page through the sets

`list_sets()` returns one page of sets. A page answers a resumption token with `completeListSize` and `cursor`; pass the token back for the next page. Zenodo serves about 48,000 sets, 50 per page:

```python
page = await client.oai.list_sets()
print(page.resumption_token.complete_list_size)
```

```text
48380
```

## List records and identifiers

`list_records()` and `list_identifiers()` take an optional `metadata_prefix` (`oai_dc` by default; Zenodo also serves `datacite`) and optional `from_`, `until`, and `oai_set` (dates in `YYYY-MM-DD`, sets like `user-ror-data`). `iterate_records()` and `iterate_identifiers()` follow the resumption tokens until the repository reports the end of the list:

```python
page = await client.oai.list_records("oai_dc", from_="2026-11-20")
record = page.records[0]
print(record.header.identifier, record.metadata_prefix)
```

```text
oai:zenodo.org:24234890 oai_dc
```

```python
shown = 0
async for header in client.oai.iterate_identifiers(oai_set="user-ror-data"):
    print(header.identifier, header.datestamp)
    shown += 1
    if shown == 3:
        break
```

```text
oai:zenodo.org:5534443 2024-05-09T16:19:20Z
oai:zenodo.org:15132361 2025-04-28T17:27:08Z
oai:zenodo.org:17703052 2025-12-16T15:13:04Z
```

## Get one record

`get_record()` fetches one record by its OAI identifier. An unknown identifier raises `NotFoundError`; a bad date or prefix raises `ConfigurationError`:

```python
answer = await client.oai.get_record("oai:zenodo.org:24378467", "oai_dc")
print(len(answer.record.metadata), "characters of metadata")
dc = answer.record.dublin_core
print(dc.title, dc.creator, dc.date)
```

```text
10616 characters of metadata
['ROR data release'] ['DataCite'] ['2026-11-19']
```

Records under a prefix other than `oai_dc`, for example `datacite`, carry no `dublin_core`; their metadata stays the raw XML string. The typed parse is described on the [core OAI-PMH page](../../bibliofabric/oai.md).

## Error behavior

Zenodo answers OAI errors with HTTP 422 and an `error` element in the body, so the client builds the harvester with `error_status=422`; only that status is read as an OAI answer. `noRecordsMatch` and `noSetHierarchy` map to empty pages, `idDoesNotExist` to `NotFoundError`, and the remaining codes to `ConfigurationError`. A rate limit or server fault raises its own bibliofabric exception instead of being parsed as XML. Error handling is covered in [errors](../../guide/errors.md).

## Sync usage

The sync twin behaves the same:

```python
from bibliofabric.zenodo import ZenodoSyncClient

with ZenodoSyncClient() as client:
    shown = 0
    for header in client.oai.iterate_identifiers("oai_dc", from_="2026-11-20"):
        print(header.identifier)
        shown += 1
        if shown == 1:
            break
```

```text
oai:zenodo.org:23669037
```

## Where to go next

- [The core OAI-PMH harvester](../../bibliofabric/oai.md) for the constructor, the models, and the token walk.
- [Upstream quirks](../upstream-quirks.md) for the OAI error codes and page sizes.

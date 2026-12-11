---
title: The OAI-PMH harvester
---

# The OAI-PMH harvester

Several scholarly repositories expose their oldest and most complete
metadata through OAI-PMH 2.0, an XML protocol with six verbs. The core
ships one harvester, `OaiPmhResource` in `bibliofabric._async.oai` (sync
twin `OaiPmhSyncResource`; both are also exported from the package root as
`bibliofabric.OaiPmhResource` and `bibliofabric.OaiPmhSyncResource`), that
any client mounts on its repository's
endpoint: `client.oai` returns it. The XML answers go through the shared
`decode_xml` decoder into the typed pydantic models of `bibliofabric.oai`,
so every client serves the same OAI surface.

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

## Constructor

`OaiPmhResource(client, *, endpoint, error_status=None)`:

- `client` is the HTTP client that sends the requests.
- `endpoint` is the absolute URL of the OAI-PMH endpoint, for example
  `https://zenodo.org/oai2d` or `https://oaipmh.arxiv.org/oai`.
- `error_status` is the HTTP status the repository answers with when the
  body carries an OAI-PMH `error` element. Zenodo maps its OAI errors to
  422, so `ZenodoClient` passes 422. `None`, the default, is the
  OAI-PMH standard behavior: errors arrive with HTTP 200, and every
  error status raises through the usual error mapping. arXiv behaves
  this way.

You rarely build the resource yourself; `client.oai` wires the endpoint
and the error status of your repository.

## The verbs

Nine methods cover the six OAI-PMH verbs. The defaults follow Zenodo's
dialect: `metadata_prefix="oai_dc"`, and the set selector is `oai_set`.

- `identify()` answers `OaiIdentifyResponse` with the repository name,
  its earliest datestamp, and its granularity.
- `list_metadata_formats()` answers `OaiFormats` with the metadata
  prefixes the repository serves.
- `list_sets(resumption_token=)` answers one page of `OaiSets`.
- `list_identifiers(metadata_prefix, from_=, until=, oai_set=,
  resumption_token=)` answers one page of `OaiIdentifiers`.
- `list_records(...)` answers one page of `OaiRecords`.
- `get_record(identifier, metadata_prefix=)` answers
  `OaiRecordResponse`; pass the full OAI identifier, such as
  `oai:zenodo.org:24378467`.
- `iterate_records(...)` and `iterate_identifiers(...)` yield every
  record or header that matches, following resumption tokens until the
  repository reports the end of the list.
- `iterate_pages(verb, metadata_prefix=, from_=, until=, oai_set=,
  resumption_token=, limit=, include_raw=)` yields the pages of one
  `ListRecords`, `ListIdentifiers`, or `ListSets` chain as `OaiPage`
  objects, with the serialized `<record>` elements and the typed error
  of a page when you ask for them.

`OaiRecord.metadata` keeps the raw XML string of the metadata element
together with the `metadata_prefix` that produced it and the namespace
URI of that prefix. With `metadata_prefix="oai_dc"`, the one prefix every
OAI-PMH repository must serve, the record also carries `dublin_core`, a
typed `OaiDublinCore` parse of that payload: each of the 15 Dublin Core
elements is a list of strings in document order, and an element the
payload omits answers an empty list. Records under any other prefix keep
`dublin_core` as `None`, and attributes such as `xml:lang` are not kept.

```python
answer = await client.oai.get_record("oai:arXiv.org:2005.14165v4")
dc = answer.record.dublin_core
print(dc.title)
print(dc.creator[:3])
print(dc.date)
```

```text
Language Models are Few-Shot Learners
['Brown, Tom B.', 'Mann, Benjamin', 'Ryder, Nick']
['2020-05-28', '2020-07-22']
```

## The resumption token walk

Every `List*` answer carries a `resumption_token` with the token string
and, when the repository sends them, the `complete_list_size` and
`cursor` attributes. Pass the token string back as `resumption_token`
for the next page. Per OAI-PMH 2.0, a request that carries a token
sends only `verb` and `resumptionToken`; `from_`, `until`, and `oai_set`
select the first page only. The iterators do this walk for you:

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

## Raw pages

`iterate_pages` walks one resumption chain and yields an `OaiPage` per
answer, so you can parse the answer yourself, for example a CERIF or
MARCXML payload that bibliofabric does not model. Set `verb` to
`ListRecords`, `ListIdentifiers`, or `ListSets`; the page fills the item
list that fits the verb (`records`, `headers`, or `sets`) and leaves the
other two empty. With `include_raw=True`, a `ListRecords` page also
fills `raw_records` with the serialized `<record>` elements. Each page
carries `response_date` and its `resumption_token` with the `cursor`
and `complete_list_size` attributes when the repository sends them.

Pass `resumption_token` to resume a chain from a token you saved
earlier; the token accepts a plain string or an `OaiResumptionToken`,
and that first request sends only `verb` and `resumptionToken`, as
OAI-PMH 2.0 requires. A blank token ends the walk without a request,
because an empty `resumptionToken` element means the list is complete.
`limit` stops the walk once it has served that many items in total, and
the page that crosses the limit is yielded whole. The walk ends when a
page carries no new token and when the repository repeats a token of
the chain (immediately or after several pages), which stops an endpoint
that cycles its tokens from looping.

`ListSets` sends no `metadataPrefix` (OAI-PMH 2.0 section 4.6 gives the
verb only an optional resumption token), and passing `from_`,
`until`, or `oai_set` raises `ConfigurationError`.

```python
async for page in client.oai.iterate_pages(
    "ListRecords", oai_set="user-ror-data", include_raw=True
):
    for record_xml in page.raw_records:
        parse_cerif_record(record_xml)
```

## Error mapping

The `error` element of an answer maps to the bibliofabric exceptions:

- `noRecordsMatch` and `noSetHierarchy` answer an empty page instead of
  an exception. On `iterate_pages` the chain ends with one page whose
  `error` field carries the typed `OaiError`, so you can tell an empty
  set from an empty page.
- `idDoesNotExist` raises `NotFoundError`. Every mapped error also
  carries the `request` and the `response` of the failed call, so you
  can inspect the URL, the status, and the raw XML.
- An `<error>` element without a `code` attribute raises
  `OaiRequestError` with its message text and an empty `code`.
- `badResumptionToken` raises `BadResumptionTokenError`. Per OAI-PMH
  2.0 section 3.5 the harvest is restartable: catch this exception and
  start the chain again from the first page, a bounded number of times.
- `badArgument`, `badVerb`, and `cannotDisseminateFormat` raise
  `ConfigurationError`.
- Every other code raises `OaiRequestError`, which carries the OAI code
  in `.code` and the repository's message in `.oai_message`.

Only the configured `error_status` counts as an OAI answer; a rate limit
or server fault raises its own exception and is never parsed as XML.

## Sync usage

The generated twin `OaiPmhSyncResource` mirrors the class method for
method:

```python
from bibliofabric.zenodo import ZenodoSyncClient

with ZenodoSyncClient() as client:
    for header in client.oai.iterate_identifiers("oai_dc"):
        print(header.identifier)
        break
```

```text
oai:zenodo.org:23669037
```

## API reference

::: bibliofabric.oai
    options:
      heading_level: 3
      show_source: false

::: bibliofabric._async.oai.OaiPmhResource
    options:
      heading_level: 3
      show_source: false
      members:
        - identify
        - list_metadata_formats
        - list_sets
        - list_identifiers
        - list_records
        - get_record
        - iterate_pages
        - iterate_records
        - iterate_identifiers

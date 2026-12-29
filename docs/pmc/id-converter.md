---
title: "PMC ID Converter"
---

# ID Converter

The ID Converter answers the identifiers PMC holds for an article: its PMCID,
PMID, DOI, and, for an author manuscript, the manuscript id. It "will only
return related IDs if the article is in PubMed Central", so an article that
is in PubMed but not in PMC is a miss. The route is one URL,
`https://pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles/`, and every
argument travels in the query string.

## One id

```python
async with PmcClient() as client:
    ids = await client.articles.get("10.1136/archdischild-2015-309789")
    print(ids.pmcid, ids.pmid, ids.doi)
    if await client.articles.exists("PMC99999999"):
        print("in PMC")
```

The type of the id follows its shape, as in the upstream auto-detection:

| Shape | Type | Sent as |
|---|---|---|
| `PMC7611378`, `https://pmc.ncbi.nlm.nih.gov/articles/PMC7611378/` | `pmcid` | `PMC7611378` |
| `27102758`, `https://pubmed.ncbi.nlm.nih.gov/27102758/` | `pmid` | `27102758` |
| `10.1136/archdischild-2015-309789`, `https://doi.org/...` | `doi` | the bare DOI in lower case |
| `NIHMS1875253` | `mid` | upper case |

A bare number is a PMID because a PMCID without its prefix would read as
one. `get()` raises `NotFoundError` when the converter reports
`Identifier not found in PMC`, and `ConfigurationError` when the shape of
the id matches no type.

With `versions=True` the answer lists every version of the article under
`ids.versions`, each with its versioned PMCID (`PMC10000338.2`) and a
`current` flag; `ids.current_version` returns the version PMC shows for the
versionless id. `show_aiid=True` adds the article instance id.

## Many ids

```python
resolved = await client.articles.batch_get(dois, field="doi")
missing = [doi for doi in dois if doi not in resolved]
```

`batch_get()` normalizes and deduplicates the ids, splits them into chunks
of at most 200, and requests the chunks concurrently. It returns a dict
keyed by the id you passed, in its normalized spelling: a DOI URL becomes
the bare lower-case DOI, a PMCID URL the bare `PMC` id. An id the converter
cannot resolve is absent, so the missing ids are the ones not in the dict.

`field` names the id type (`"pmcid"`, `"pmid"`, `"doi"`, or `"mid"`). Leave
it out to read the type from the shapes; one call takes one type, and a
batch that mixes them raises `ConfigurationError` before any request. Pass
`field="pmcid"` to send bare numbers as PMCIDs: the client then sends them
with the `PMC` prefix.

The upstream answers a request with more than 200 ids with HTTP 400 and no
record. The client never sends such a request: `batch_size` is capped at
200.

## Errors and warnings

| Answer | Behavior |
|---|---|
| HTTP 200, `status: "ok"` | The records are validated into `ArticleIds`. |
| HTTP 200, a record with `errmsg` | A miss: absent from `batch_get()`, `NotFoundError` from `get()`. |
| HTTP 400, `status: "error"` | `APIError` with the message of the `errors` list (201 ids, a malformed id, an unknown `idtype`). |
| HTTP 200, `status: "error"` or no `records` list | `APIError`; a rejected request never reads as an empty batch. |
| `request.warnings` | Kept in `client.articles.last_warnings`, for example that `tool` or `email` is missing. |

`pmid` arrives as a number on the wire; the model holds it as text, as the
other clients do.

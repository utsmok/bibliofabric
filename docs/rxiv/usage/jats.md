---
title: "bioRxiv and medRxiv: JATS XML"
---

# JATS XML

`client.details.download_jats()` fetches the JATS XML source of one preprint version and returns it as text. Every version carries a `jatsxml` URL on the content host (`www.biorxiv.org` or `www.medrxiv.org`), and the method GETs that URL, so a download costs one request against the content host, not the API host. The client follows redirects, because the content host redirects its `content/early` paths. Later blocks reuse the `client` from the first block.

```python
from bibliofabric.rxiv import RxivClient

client = RxivClient()
```

## Download the version you already have

The form to prefer passes the `Preprint` record, and its `jatsxml` URL is fetched as is:

```python
versions = await client.details.by_doi("10.64898/2026.12.02.26369545", server="medrxiv")
print(versions[-1].jatsxml)
```

```text
https://www.medrxiv.org/content/early/2026/12/04/2026.12.02.26369545.source.xml
```

```python
text = await client.details.download_jats(versions[-1])
print(len(text.encode()), "bytes")
print(text[:50])
```

```text
13171 bytes
<article xml:lang="en" xmlns:hw="org.highwire.hpp"
```

## Download by DOI

The method also accepts a DOI in the forms `by_doi()` accepts: the bare DOI, a `doi.org` URL, and the content page URL of bioRxiv or medRxiv. The DOI form resolves the preprint through the `details` route first, so a download by DOI costs one or two API requests plus one content-host request. `server` names the server of a bare DOI; without it the preprint is looked up on bioRxiv and then medRxiv, as `by_doi()` does. `version` picks one version when the preprint has several, newest by default.

```python
text = await client.details.download_jats(
    "10.64898/2026.12.02.26369545", server="medrxiv", version=1
)
print(text[:50])
```

```text
<article xml:lang="en" xmlns:hw="org.highwire.hpp"
```

## Errors

A record with no usable `jatsxml` URL raises `ConfigurationError` before a request. An unknown DOI raises `NotFoundError`, and a `version` the API does not report raises `NotFoundError` after the details lookup. The content host answers Cloudflare 429 and 503 pages under load, which raise through the usual error mapping (see [errors](../../guide/errors.md)).

## Sync usage

`RxivSyncClient` has the same method without `await`:

```python
from bibliofabric.rxiv import RxivSyncClient

with RxivSyncClient() as client:
    text = client.details.download_jats(
        "10.64898/2026.12.02.26369545", server="medrxiv"
    )
    print(text[:50])
```

```text
<article xml:lang="en" xmlns:hw="org.highwire.hpp"
```

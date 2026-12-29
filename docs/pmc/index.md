---
title: "PubMed Central (PMC)"
---

# PubMed Central (PMC)

The Pmc client (`bibliofabric.pmc`) reads two services of the United States
National Library of Medicine that share no host with the E-utilities: the
[PMC ID Converter](https://pmc.ncbi.nlm.nih.gov/tools/id-converter-api/),
which resolves the identifiers of the articles that are in PubMed Central,
and the Open Access Subset [Open Data bucket](https://registry.opendata.aws/ncbi-pmc/),
which holds the full text of the articles whose licence allows reuse. Calls
return typed Pydantic models through an async client and a generated sync
twin. The client is named after its source and is separate from the
[PubMed](../pubmed/index.md) client because neither route is an E-utility.

## Credentials

Neither host needs a credential. The ID Converter asks every caller to send a
`tool` and an `email` parameter; the client sends `tool=bibliofabric` and
uses `PMC_EMAIL`, or `PMC_MAILTO` when no email is set. Without an email the
converter answers and lists a warning in `request.warnings`, which
`client.articles.last_warnings` reports. The client paces itself to 3
requests per second on each host with 5 concurrent requests; tune both with
`PMC_MAX_REQUESTS_PER_SECOND` and `PMC_MAX_CONCURRENCY` (see the
[settings guide](../guide/settings.md)). The API key of the E-utilities does
not apply: the ID Converter documents none.

## Quick start

```python
import asyncio

from bibliofabric.pmc import PmcClient


async def main() -> None:
    async with PmcClient() as client:
        ids = await client.articles.get("PMC7611378")
        print(ids.pmcid, ids.pmid, ids.doi)

        # Up to 200 ids of one type per request, requested concurrently.
        resolved = await client.articles.batch_get(
            ["10.1371/journal.pone.0000308", "10.1136/archdischild-2015-309789"],
            field="doi",
        )
        for doi, ids in resolved.items():
            print(doi, "->", ids.pmcid)

        manifest = await client.opendata.manifest("PMC1817752")
        print(manifest.license_code, manifest.pdf_url)


asyncio.run(main())
```

## Sync quick start

```python
from pathlib import Path

from bibliofabric.pmc import PmcSyncClient

with PmcSyncClient() as client:
    for version in client.opendata.versions("PMC11370360"):
        print("version", version)

    objects = client.opendata.objects("PMC11370360")
    print(len(objects), "objects")

    manifest = client.opendata.manifest("PMC11370360")
    client.opendata.download(manifest.xml_url, Path("article.xml"))
```

Use the sync client in scripts, notebooks, or threads; it never starts or
touches an event loop. See
[async and sync clients](../guide/async-sync.md) for when each fits.
Both variants take the same parameters and raise the same errors.

## What the client offers

| Attribute | Returns | Methods |
|---|---|---|
| `client.articles` | `ArticleIds` records | `get`, `exists`, `batch_get` |
| `client.opendata` | versions, `ObjectInfo` records, `ArticleManifest`, files | `versions`, `objects`, `manifest`, `download` |

`client.articles.get(id)` reads the type of the id from its shape: `PMC7611378`
or its `pmc.ncbi.nlm.nih.gov/articles/` URL is a PMCID, a bare number is a
PMID (as upstream), `10.1136/...` is a DOI, and `NIHMS1875253` is a
manuscript id. `batch_get()` takes up to 200 ids of one type, chunks at that
ceiling, and returns the records keyed by the id you passed; an id the
converter cannot resolve is absent, and `get()` raises `NotFoundError` for
it. Pass `versions=True` to list every version of an article. The converter
has no search, so `search`, `iterate`, `collect`, `first`, and `count`
raise `ConfigurationError`.

`client.opendata` reads the bucket one article at a time. `versions(pmcid)`
returns the version numbers the bucket holds, `objects(pmcid, version)`
every file of one version, and `manifest(pmcid, version)` the metadata
record that names the licence and the files with their md5. `version=None`
takes the highest version. `download()` streams an object to a file and
checks the md5 that a manifest URL declares.

## The Open Access Subset and its licences

PMC holds the full text of every article in the archive, but it may
redistribute only what the licence allows. The Open Access Subset is the
part whose licences allow text mining and other secondary analysis, and the
bucket is its cloud copy: about 8 million article versions on 2026-09-01,
each in a folder `PMC<number>.<version>/` with the JATS XML, a plain text
rendering, a JSON manifest, and, "when permissible by the publishers'
licenses", the PDF and the media files.

The subset has collections with different terms, and the manifest says which
one a version belongs to:

| Manifest | Collection | What it means for redistribution |
|---|---|---|
| `license_code` `CC0`, `CC BY`, `CC BY-SA`, `CC BY-ND` | Open access, commercial use allowed | The Creative Commons terms apply; credit the source and pass the licence on. |
| `license_code` `CC BY-NC`, `CC BY-NC-ND`, `CC BY-NC-SA` | Open access, non-commercial use only | Redistribute non-commercially, under the same licence terms. |
| `is_manuscript: true`, `license_code: "TDM"`, `is_pmc_openaccess: false` | Author manuscripts | The full text is available for text mining and may be used under fair use. This is not an open licence. The bucket withholds the PDF and the media of these versions. |
| `license_code: null` | No licence recorded | The manifest states no permission. Ask the publisher or leave the version out. |

`is_historical_ocr: true` marks the scanned back files, whose text comes
from optical character recognition, and `is_retracted: true` a version that
was retracted; neither changes the licence. Of 81 manifests read on
2026-12-29, 49 carried a licence that allows commercial use (48 `CC BY`,
1 `CC0`), 17 a non-commercial one, 10 were author manuscripts with `TDM`,
and 5 had no licence code.

NLM's terms for the dataset ask users to acknowledge NLM as the source, to
redistribute only data that is licensed for redistribution, and to keep
distributed copies current or say that they are not. The full terms are in
the `README.txt` at the bucket root. See the
[Open Access Subset page](https://pmc.ncbi.nlm.nih.gov/tools/openftlist/)
for the current definitions of the collections.

## Examples

Runnable scripts live in
[packages/bibliofabric/examples/pmc](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/pmc):

- [`quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/pmc/quickstart.py): resolve DOIs, list versions, read a manifest.
- [`sync_quickstart.py`](https://github.com/utsmok/bibliofabric/blob/main/packages/bibliofabric/examples/pmc/sync_quickstart.py): the same lookups with the sync client, and one verified download.

## Next

- [ID Converter](id-converter.md): id types, batches, versions, and errors.
- [Open Data bucket](open-data.md): versions, objects, manifests, and downloads.
- [Upstream quirks](upstream-quirks.md): the 200-id ceiling, the redirect from the old URL, and the bucket's layout.
- [API reference](reference.md): every public class generated from the source.

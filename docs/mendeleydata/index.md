---
title: "Mendeley Data"
---

# Mendeley Data

The Mendeley Data client (`bibliofabric.mendeleydata`) is a Python client
for the public API of [Mendeley Data](https://data.mendeley.com), the
research data repository of Elsevier. It reads one dataset, its versions,
files, folders, registered snapshot and usage counts, the tenant that owns
it, and it harvests every published dataset through the OAI-PMH repository.
Every call returns a typed Pydantic model. The client ships an async client
and a generated sync twin with the same API. Install follows the
[setup guide](../guide/setup.md).

## Credentials

The public API needs no credentials and publishes no rate limit. The client
keeps a polite pace of two requests per second; `MENDELEYDATA_MAX_REQUESTS_PER_SECOND`
and the other settings follow the [settings guide](../guide/settings.md).
`MENDELEYDATA_MAILTO` puts a contact address into the `User-Agent`.

The documented API at `https://api.data.mendeley.com` is a different
surface: it adds a dataset list and a search route, it writes, and it
answers 401 without a bearer token that Elsevier issues per registered
client. This client does not use it.

## Quick start

```python
import asyncio

from bibliofabric.mendeleydata import MendeleyDataClient, normalize_mendeley_data_doi


async def main():
    async with MendeleyDataClient() as client:
        dataset = await client.datasets.get_by_doi("10.17632/2ysyhzww6t")
        print(dataset.versioned_doi, dataset.version, len(dataset.files))

        # The versioned DOI names version 1, and the normalizer splits it
        # into the dataset id and the version. The record of an older
        # version has no files, so its files come from the files route.
        first = normalize_mendeley_data_doi("10.17632/2ysyhzww6t.1")
        files = await client.datasets.files(
            first.dataset_id, folder_id="root", version=1
        )
        print([f.filename for f in files])


asyncio.run(main())
```

The script prints the dataset of the latest version with its files, then
the files in the root folder of version 1. The full example is
`packages/bibliofabric/examples/mendeleydata/quickstart.py`.

## Two DOI forms

Every dataset has a DOI in the Mendeley Data prefix, and the DOI comes in
two forms. `10.17632/<id>` names the dataset and resolves to its latest
version. `10.17632/<id>.<version>` names one published version. About
28,000 DataCite records cite a Mendeley Data DOI in a supplement relation
(fetchpdf measurement, 2026-12), so a reader of such relations meets both
forms.

`client.datasets.get_by_doi(doi)` accepts both, the `doi:` spelling, a
doi.org URL, and the dataset page of the site. The unversioned form fetches
the latest version and its files in one request. The versioned form fetches
that version. `normalize_mendeley_data_doi(doi)` returns the same split as
`MendeleyDataDoi(dataset_id, version)` for callers that build their own
requests. The API itself takes the bare id only and answers HTTP 400 for a
DOI in the path, so the client always splits the DOI before the request.

An older version needs more than one request. The record of the latest
version carries its files across every folder; the record of an older
version has no files and a size of 0 (2026-12-29). For an older version,
list the root folder and every folder through the files route, or call
`iter_files(id, version=...)`, which does both and yields every file.

## Every dataset: OAI-PMH

The public API has no list or search route; `GET /datasets` and
`/search` answer 404 on it (2026-12-29). The OAI-PMH repository at
`https://data.mendeley.com/oai` is the public list route, and the
repository's own documentation recommends it for a full harvest. The
client mounts the shared harvester as `client.oai`:

```python
async for record in client.oai.iterate_records("oai_dc"):
    print(record.header.identifier)
```

The repository serves the `oai_dc`, `datacite`, and `oai_datacite`
prefixes, 50 records per page, and identifies a record as
`oai:data.mendeley.com/<id>.<version>`. `oai_dc` records parse into
`record.dublin_core`; the DataCite prefixes stay as raw XML in
`record.metadata`.

## Errors arrive in a body with status 200

The API keeps the HTTP status at 200 and writes the error into the JSON
body. `{"error": 404}` means an unknown version or file,
`{"error": {"message": "error - dataset not found", "status": 404}}` an
unknown dataset, and `{"error": 400}` a rejected request, for example the
files route without `folder_id` and `version`. The client reads every JSON
answer and raises the error the body names: `NotFoundError` for 404,
`ConfigurationError` for 400. A caller never sees an error body as an
empty list. See [upstream quirks](upstream-quirks.md) for the dates and
the full list.

## Sync quick start

`MendeleyDataSyncClient` is generated from the async source and takes the
same calls without `async`:

```python
from bibliofabric.mendeleydata import MendeleyDataSyncClient

with MendeleyDataSyncClient() as client:
    dataset = client.datasets.get("2ysyhzww6t")
    print(dataset.versioned_doi)
```

## Resources

| Resource | Routes |
|---|---|
| `client.datasets` | one dataset by id or DOI, versions, snapshot, files of one folder, every file of a version, folders, one file, file URL, file download, `batch_get` |
| `client.metrics` | usage counts of one dataset |
| `client.customers` | the tenant that owns a dataset |
| `client.oai` | the six OAI-PMH verbs of the repository |

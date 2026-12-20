---
title: "Zenodo: Deposits"
---

# Deposits

`client.depositions` covers Zenodo's legacy deposit API at `/api/deposit/depositions`: it lists your depositions, creates and edits drafts, uploads files, and publishes. Every call returns a `ZenodoDeposition` model. Unlike the read-only records client, this resource changes data on Zenodo, and `publish()` is irreversible: it mints a DOI.

## Credentials

Every route on this resource needs credentials; public reads on `client.records` do not. Set `ZENODO_API_TOKEN` for a personal token, or authenticate as an OAuth2 application with `ZENODO_OAUTH_CLIENT_ID` and `ZENODO_OAUTH_CLIENT_SECRET`. The client requests the default scope `deposit:write deposit:actions`; set `ZENODO_OAUTH_SCOPE` to change it. Constructor arguments `api_token=`, `oauth_client_id=`, `oauth_client_secret=`, and `oauth_scope=` override the environment values. Without credentials, the resource raises `AuthError`:

```python
import asyncio

from bibliofabric.zenodo import ZenodoClient


async def main():
    async with ZenodoClient() as client:
        await client.depositions.list()


asyncio.run(main())
```

```text
bibliofabric.exceptions.AuthError: API request failed with status 403 (status: 403, URL: https://zenodo.org/api/deposit/depositions): message=Permission denied.
```

When both a token and OAuth credentials are present, the client prefers the token.

## What the resource offers

| Method | What it does |
|---|---|
| `list(status=, q=, page=, page_size=, all_versions=)` | lists the depositions of the authenticated account |
| `get(deposition_id)` | fetches one deposition |
| `create(metadata=...)` | creates a draft, optionally with an initial metadata block |
| `update(deposition_id, metadata)` | replaces the metadata block of a draft |
| `upload_file(deposition_id, file, filename=, bucket_url=)` | uploads one file into the draft's bucket |
| `delete_file(deposition_id, file_id)` | deletes one file from a draft |
| `delete(deposition_id)` | deletes an unpublished draft |
| `edit(deposition_id)` / `discard(deposition_id)` | unlocks a published deposition for metadata edits, or throws the edits away |
| `new_version(deposition_id)` | opens a new-version draft from a published deposition |
| `publish(deposition_id)` | publishes a draft; irreversible, mints a DOI |

`list()` returns all depositions, not a `Page`; pass `page=` and `page_size=` to walk long lists.

## A publishing run

One upload run looks like this. The metadata block takes the fields Zenodo's deposit API documents (`title`, `upload_type`, `creators`, `description`, and friends):

```python
deposition = await client.depositions.create(
    {
        "title": "Field survey 2026",
        "upload_type": "dataset",
        "creators": [{"name": "Doe, Jane"}],
        "description": "Survey measurements from the 2026 season.",
    }
)

file = await client.depositions.upload_file(deposition.id, "survey_2026.csv")

published = await client.depositions.publish(deposition.id)
print(published.metadata["title"], published.links.get("self_doi"))
```

Publishing creates the DOI immediately and cannot be undone. Practice the run on Zenodo's sandbox first: `ZenodoClient(base_url="https://sandbox.zenodo.org/api")` accepts the same calls with a sandbox account, and depositions there carry no real DOI.

## Files and new versions

`upload_file()` puts one file into the draft's bucket over Zenodo's bucket endpoint, which accepts files up to 50 GB. Pass a filesystem path or raw `bytes`; raw bytes need `filename=`, and `bucket_url=` targets a bucket other than the deposition's default:

```python
file = await client.depositions.upload_file(dep_id, Path("/data/notes.csv"))
file = await client.depositions.upload_file(dep_id, b"col\n1\n", filename="notes.csv")
```

Zenodo versions a record by publishing a new version, not by editing in place. `new_version()` opens a draft that starts with the files of the published record; upload the new files, remove the old ones with `delete_file()`, then publish the draft. By default the method follows Zenodo's `links.latest_draft` redirect and returns the new draft, so its `id` and `links.bucket` are ready to use; pass `follow_latest_draft=False` to keep the parent deposition answer. `edit()` and `discard()` change metadata of a published deposition without a new version: `edit()` unlocks it, `update()` replaces the metadata block, and `publish()` locks it again.

## Where to go next

- [Records](records.md): reading published records, versions, files, and citations, with no credentials.
- [Upstream quirks](../upstream-quirks.md): what the live Zenodo API does that its documentation does not say.
- [Settings](../../guide/settings.md): the `ZENODO_` variables.

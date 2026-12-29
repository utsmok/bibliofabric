---
title: "Internet Archive Scholar"
---

# Internet Archive Scholar

The InternetArchiveScholar client (`bibliofabric.internetarchivescholar`)
reads the fatcat catalog that [Internet Archive
Scholar](https://scholar.archive.org) serves at
`https://scholar.archive.org/api/fatcat/v2`. The catalog describes
scholarly papers: a `work` groups the versions of one paper, a `release`
is one version, a `container` is the journal, a `file` is a document that
releases share, and a `creator` is a person. The client also wraps the
full-text route, which answers a Wayback Machine capture of the paper's
file with an HTTP 302, and it downloads such a capture. Every call returns
a typed Pydantic model. The client ships an async client and a generated
sync twin with the same API. Install follows the
[setup guide](../guide/setup.md).

The fatcat metadata is in the public domain. An archived copy (a capture)
keeps the licence of the original file: the Archive crawled it, it did not
publish it.

## Credentials

The read routes need no credentials and the source publishes no rate
limit. The client keeps a polite pace of one request per second with two
concurrent requests; `INTERNETARCHIVESCHOLAR_MAX_REQUESTS_PER_SECOND` and
the other settings follow the [settings guide](../guide/settings.md).
`INTERNETARCHIVESCHOLAR_MAILTO` puts a contact address into the
`User-Agent`.

The write routes of the catalog (create, update, delete, bulk create, add
a file URL) need an `X-API-Key` header and are not part of this client.

## Quick start

```python
import asyncio

from bibliofabric.internetarchivescholar import InternetArchiveScholarClient


async def main():
    async with InternetArchiveScholarClient() as client:
        release = await client.releases.by_doi("10.1371/journal.pone.0000308")
        print(release.title, release.release_year, release.license_slug)
        print(release.doi, release.pmid, release.pmcid)

        work = await client.releases.work(release.id)
        versions = await client.works.releases(work.id)
        print("versions:", versions.total)

        # The route answers 302; the client reads the Location and does
        # not follow it.
        capture = await client.releases.lookup_fulltext("doi", release.doi)
        print(capture.capture_url, capture.captured_at)


asyncio.run(main())
```

The script prints the release behind the DOI with its identifiers, the
number of versions in its work, and the archived copy the Archive holds.
The full example is
`packages/bibliofabric/examples/internetarchivescholar/quickstart.py`.

## Full text: one answer, two misses

`client.releases.lookup_fulltext(id_type, id_value)` sends one request per
identifier and never follows the redirect. A found answer is a
`FulltextCapture` with the capture URL, the 14-digit capture timestamp,
and the original URL of the file. The two misses raise:

| Answer | Error | What it means |
|---|---|---|
| 302 with a `Location` | returns `FulltextCapture` | the Archive holds an archived copy |
| 404 `no release found with doi of <X>` | `ReleaseNotFoundError` | no release carries the identifier under that type; another identifier (PMID) may find it |
| 404 `no fulltext for doi:<X>` | `NoFulltextError` | the release is known and holds no archived copy; asking again cannot change the answer |

Both errors subclass `NotFoundError`, so a caller that catches the 404
error keeps working, and both carry the text the Archive sent in
`error.message`.

`client.releases.fulltext(doi=, pmid=)` asks by the lower-cased DOI and
by PMID only when the DOI names no release. A release answers under every
identifier it carries, so a second request after `NoFulltextError` would
return the same miss.

## DOIs are lower-cased

The lookup routes are case-sensitive and the catalog stores DOIs in lower
case: `10.1371/JOURNAL.PONE.0000308` answers `no release found`, while
`10.1371/journal.pone.0000308` answers the release (measured
2026-11-21 and 2026-12-29). `by_doi()` and `fulltext()` lower-case the
DOI and accept a `doi:` spelling or a doi.org URL; `lookup()` and
`lookup_fulltext()` send the value as given, because the other identifier
types are not known to be case-insensitive.

## Downloading a capture

```python
async with InternetArchiveScholarClient() as client:
    capture = await client.releases.fulltext(doi="10.1371/journal.pone.0000308")
    await client.releases.download_capture(capture.capture_url, "paper.pdf")
```

The download requests the raw form of the capture URL (the `id_`
modifier after the timestamp), with nothing but a `User-Agent`, and paces
itself in the `wayback` rate class at one request every 8 seconds. The
archived bytes are whatever the Archive crawled, usually a PDF; the
client does not check. See [upstream quirks](upstream-quirks.md) for why
the plain capture URL returns an HTML viewer page instead.

## Sync quick start

`InternetArchiveScholarSyncClient` is generated from the async source and
takes the same calls without `async`:

```python
from bibliofabric.internetarchivescholar import InternetArchiveScholarSyncClient

with InternetArchiveScholarSyncClient() as client:
    release = client.releases.by_doi("10.1371/journal.pone.0000308")
    capture = client.releases.lookup_fulltext("doi", release.doi)
    print(capture.capture_url)
```

## Resources

| Resource | Routes |
|---|---|
| `client.releases` | lookup by 14 identifier types, get by uuid, full text, DOI-then-PMID full text, the container and work of a release, the files and contributors of a release, capture download |
| `client.works` | lookup by legacy ident, get, the releases (versions) of a work |
| `client.containers` | lookup by ISSN-L, print or electronic ISSN, Wikidata QID or legacy ident, get, the releases of a container |
| `client.creators` | lookup by ORCID or legacy ident, get, the releases of a creator |
| `client.files` | lookup by SHA-1, SHA-256, MD5 or legacy ident, get, the releases that share a file |

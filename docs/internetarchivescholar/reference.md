---
title: "Internet Archive Scholar API reference"
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.internetarchivescholar.InternetArchiveScholarClient
    options:
      members:
        - releases
        - works
        - containers
        - creators
        - files
        - health
        - request

The sync twin `InternetArchiveScholarSyncClient` mirrors the client method
for method and exports from the same module:
`from bibliofabric.internetarchivescholar import InternetArchiveScholarSyncClient`.

## Settings

::: bibliofabric.internetarchivescholar.InternetArchiveScholarSettings
    options:
      members: []

## Resources

Every resource inherits `get` and `exists` from the shared base. An entity
has no list or search route, so `search`, `iterate`, `collect`, `first`,
and `count` raise `ConfigurationError` on every resource. Only the members
the client adds are shown here.

::: bibliofabric.internetarchivescholar.ReleasesResource
    options:
      members:
        - get
        - exists
        - lookup
        - by_doi
        - by_pmid
        - lookup_fulltext
        - fulltext
        - container
        - work
        - files
        - contribs
        - download_capture

::: bibliofabric.internetarchivescholar.WorksResource
    options:
      members:
        - get
        - lookup
        - by_legacy_ident
        - releases

::: bibliofabric.internetarchivescholar.ContainersResource
    options:
      members:
        - get
        - lookup
        - releases

::: bibliofabric.internetarchivescholar.CreatorsResource
    options:
      members:
        - get
        - lookup
        - by_orcid
        - releases

::: bibliofabric.internetarchivescholar.FilesResource
    options:
      members:
        - get
        - lookup
        - releases

## Errors

::: bibliofabric.internetarchivescholar.ReleaseNotFoundError

::: bibliofabric.internetarchivescholar.NoFulltextError

## Identifiers and captures

::: bibliofabric.internetarchivescholar.legacy_ident

::: bibliofabric.internetarchivescholar.raw_capture_url

::: bibliofabric.internetarchivescholar.parse_capture

::: bibliofabric.internetarchivescholar.capture_time

## Models

::: bibliofabric.internetarchivescholar.Release
    options:
      members:
        - doi
        - pmid
        - pmcid
        - extid

::: bibliofabric.internetarchivescholar.models.ReleaseExtid

::: bibliofabric.internetarchivescholar.ReleaseContrib

::: bibliofabric.internetarchivescholar.models.ReleaseAbstract

::: bibliofabric.internetarchivescholar.models.ReleaseRef

::: bibliofabric.internetarchivescholar.models.ReleaseCitation

::: bibliofabric.internetarchivescholar.Container

::: bibliofabric.internetarchivescholar.Work

::: bibliofabric.internetarchivescholar.Creator

::: bibliofabric.internetarchivescholar.File
    options:
      members:
        - capture_urls

::: bibliofabric.internetarchivescholar.models.FileUrl

::: bibliofabric.internetarchivescholar.FulltextCapture
    options:
      members:
        - from_location
        - captured_at
        - raw_url

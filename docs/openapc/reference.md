---
title: OpenAPC API reference
---

# API reference

Generated from the source with mkdocstrings. Every path below is the public import path; private plumbing stays out of the pages. The sync twins mirror every async resource under the suffixed name (`OpenapcSyncClient`, `ReleasesSyncResource`, `FilesSyncResource`); their pages are identical, so they are not listed again here.

## Client

::: bibliofabric.openapc.OpenapcClient
    options:
      heading_level: 3
      show_source: false
      members:
        - releases
        - files

## Settings

::: bibliofabric.openapc.OpenapcSettings
    options:
      heading_level: 3
      show_source: false
      members:
        - concept_id
        - max_requests_per_second
        - max_concurrency

## Resources

::: bibliofabric.openapc.ReleasesResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.openapc.FilesResource
    options:
      heading_level: 3
      show_source: false

## Models

::: bibliofabric.openapc.OpenapcRelease
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.openapc.OpenapcReleaseFile
    options:
      heading_level: 3
      show_source: false

## Archive reader

::: bibliofabric.openapc.ReleaseArchive
    options:
      heading_level: 3
      show_source: false

## Release layout

::: bibliofabric.openapc.RELEASE_FILES
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.openapc.DATA_DIR
    options:
      heading_level: 3
      show_source: false

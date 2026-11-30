---
title: Dryad API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.dryad.DryadClient
    options:
      members:
        - datasets
        - versions
        - files
        - reports
        - request

The sync twin `DryadSyncClient` mirrors the client method for method and
exports from the same module: `from bibliofabric.dryad import
DryadSyncClient`.

## Settings

::: bibliofabric.dryad.DryadSettings
    options:
      members: []

## Resources

`client.datasets` inherits the generic operations from `bibliofabric.Resource`
(`get`, `search`, `iterate`, `collect`, `first`, `count`). Only the members
that the Dryad client changes or adds are shown here.

::: bibliofabric.dryad.DatasetsResource
    options:
      members:
        - browse
        - versions
        - download

::: bibliofabric.dryad.VersionsResource
    options:
      members:
        - files
        - download

::: bibliofabric.dryad.FilesResource
    options:
      members:
        - by_digest
        - download

::: bibliofabric.dryad.ReportsResource
    options:
      members:
        - names
        - download

## Filters

::: bibliofabric.dryad.DryadSearchFilters
    options:
      members: []

::: bibliofabric.dryad.DryadBrowseFilters
    options:
      members: []

## Models

::: bibliofabric.dryad.DryadDataset
    options:
      members:
        - doi
        - version_id

::: bibliofabric.dryad.DryadVersion
    options:
      members:
        - id

::: bibliofabric.dryad.DryadFile
    options:
      members:
        - id
        - version_id

::: bibliofabric.dryad.DryadAuthor
    options:
      members:
        - name

## Helpers

::: bibliofabric.dryad.normalize_dryad_doi

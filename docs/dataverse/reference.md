---
title: "Dataverse API reference"
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.dataverse.DataverseClient
    options:
      members:
        - search
        - dataverses
        - datasets
        - files
        - access
        - info
        - metrics
        - request

The sync twin `DataverseSyncClient` mirrors the client method for method
and exports from the same module: `from bibliofabric.dataverse import
DataverseSyncClient`.

## Settings

::: bibliofabric.dataverse.DataverseSettings
    options:
      members: []

## Resources

Each resource inherits the generic operations from `bibliofabric.Resource`
(`get`, `search`, `iterate`, `collect`, `first`, `count`). Only the
members that Dataverse changes or adds are shown here.

::: bibliofabric.dataverse.SearchResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count

::: bibliofabric.dataverse.DataversesResource
    options:
      members:
        - get
        - contents
        - facets
        - facet_details

::: bibliofabric.dataverse.DatasetsResource
    options:
      members:
        - get
        - exists
        - version
        - versions
        - files
        - metadata
        - export

::: bibliofabric.dataverse.FilesResource
    options:
      members:
        - get
        - exists

::: bibliofabric.dataverse.AccessResource
    options:
      members:
        - datafile
        - dataset

::: bibliofabric.dataverse.InfoResource
    options:
      members:
        - version
        - server
        - export_formats
        - metadatablocks
        - metadatablock

::: bibliofabric.dataverse.MetricsResource
    options:
      members:
        - get

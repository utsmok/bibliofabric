---
title: DSpace API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.dspace.DspaceClient
    options:
      members:
        - items
        - bitstreams
        - installation_url
        - request
        - download

The sync twin `DspaceSyncClient` mirrors the client method for method and
exports from the same module: `from bibliofabric.dspace import DspaceSyncClient`.

## Settings

::: bibliofabric.dspace.DspaceSettings
    options:
      members: []

## Resources

`ItemsResource` and `BitstreamsResource` are not `Resource` subclasses: the
REST API has no route to search items or bitstreams, only routes per id and
per item.

::: bibliofabric.dspace.ItemsResource
    options:
      members:
        - find
        - get
        - bundles
        - files

::: bibliofabric.dspace.BitstreamsResource
    options:
      members:
        - get
        - download

`ItemsSyncResource` and `BitstreamsSyncResource` are their sync twins.

## Helpers

::: bibliofabric.dspace.split_handle

::: bibliofabric.dspace.pid_identifier

## Models

Every model keeps the keys it does not name in `model_extra`.

::: bibliofabric.dspace.models.DspaceItem
    options:
      members:
        - values
        - bundles_url

::: bibliofabric.dspace.models.DspaceBundle
    options:
      members:
        - bitstreams_url

::: bibliofabric.dspace.models.DspaceFile
    options:
      members:
        - content_url

::: bibliofabric.dspace.models.DspaceChecksum
    options:
      members: []

::: bibliofabric.dspace.models.DspaceMetadataValue
    options:
      members: []

::: bibliofabric.dspace.models.DspaceLink
    options:
      members: []

## Parsing shared with DOAB and OAPEN

`parsing.py` holds the parsing the [DOAB](../doab/index.md) and
[OAPEN](../oapen/index.md) clients share. These names lived in
`bibliofabric.dspace` before the client and stay importable from there.

::: bibliofabric.dspace.DspaceWork
    options:
      members: []

::: bibliofabric.dspace.work_to_record

::: bibliofabric.dspace.parse_xoai_metadata

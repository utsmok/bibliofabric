---
title: Software Heritage API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.softwareheritage.SoftwareHeritageClient
    options:
      members:
        - origins
        - snapshots
        - revisions
        - releases
        - directories
        - contents
        - known
        - resolve
        - raw
        - extid
        - provenance
        - metadata
        - vault
        - saves
        - forges
        - stats
        - request
        - ping

The sync twin `SoftwareHeritageSyncClient` mirrors the client method for
method and exports from the same module:
`from bibliofabric.softwareheritage import SoftwareHeritageSyncClient`.

## Settings

::: bibliofabric.softwareheritage.SoftwareHeritageSettings
    options:
      members: []

## Resources

Each resource inherits the generic operations from `bibliofabric.Resource`
(`get`, `search`, `iterate`, `collect`, `first`, `count`). Only the members
that Software Heritage changes or adds are shown here.

::: bibliofabric.softwareheritage.OriginsResource
    options:
      members:
        - get
        - search
        - iterate
        - collect
        - first
        - count
        - visits
        - iterate_visits
        - visit
        - visit_latest
        - search_metadata

::: bibliofabric.softwareheritage.SnapshotsResource
    options:
      members:
        - get
        - iterate_branches
        - search

::: bibliofabric.softwareheritage.RevisionsResource
    options:
      members:
        - get
        - log
        - directory
        - directory_entry
        - vulnerabilities

::: bibliofabric.softwareheritage.ReleasesResource
    options:
      members:
        - get

::: bibliofabric.softwareheritage.DirectoriesResource
    options:
      members:
        - entries
        - entry

::: bibliofabric.softwareheritage.ContentsResource
    options:
      members:
        - get
        - raw
        - filetype
        - language
        - license

::: bibliofabric.softwareheritage.KnownResource
    options:
      members:
        - check

::: bibliofabric.softwareheritage.ResolveResource
    options:
      members:
        - resolve

::: bibliofabric.softwareheritage.RawResource
    options:
      members:
        - download

::: bibliofabric.softwareheritage.ExtidResource
    options:
      members:
        - by_extid
        - targets

::: bibliofabric.softwareheritage.ProvenanceResource
    options:
      members:
        - whereis
        - whereare

::: bibliofabric.softwareheritage.MetadataResource
    options:
      members:
        - origin_intrinsic
        - origin_extrinsic
        - authorities
        - origin_authorities
        - raw
        - citation
        - origin_citation

::: bibliofabric.softwareheritage.VaultResource
    options:
      members:
        - status
        - download

::: bibliofabric.softwareheritage.SavesResource
    options:
      members:
        - get
        - for_origin
        - iterate_bulk_requests
        - bulk_request

::: bibliofabric.softwareheritage.ForgeRequestsResource
    options:
      members:
        - get
        - list_requests

::: bibliofabric.softwareheritage.StatsResource
    options:
      members:
        - get

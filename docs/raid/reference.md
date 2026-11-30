---
title: RAiD API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.raid.RaidClient
    options:
      members:
        - raids
        - service_points
        - request

The sync twin `RaidSyncClient` mirrors the client method for method and
exports from the same module: `from bibliofabric.raid import RaidSyncClient`.

## Settings

::: bibliofabric.raid.RaidSettings
    options:
      members: []

## Resources

Each resource inherits the generic operations from `bibliofabric.Resource`
(`get`, `search`, `iterate`, `collect`, `first`, `count`, `exists`). Only
the members that RAiD changes or adds are shown here.

::: bibliofabric.raid.RaidsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - by_prefix

::: bibliofabric.raid.ServicePointsResource
    options:
      members:
        - list

## Filters

::: bibliofabric.raid.RaidFilters
    options:
      members: []

## Models

The models live in `bibliofabric.raid.models` and are re-exported from the
top-level package. They are plain Pydantic models with aliases for the wire
names (`raidAgencyUrl`, `schemaUri`, `relatedRaid`, `identifierOwner` and
the rest), `extra="allow"`, and every field optional, because a record
comes verbatim from the minting agency.

::: bibliofabric.raid.models.Raid
    options:
      members:
        - id

::: bibliofabric.raid.models.ServicePoint
    options:
      members: []

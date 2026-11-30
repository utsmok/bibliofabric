---
title: ClinicalTrials.gov API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.clinicaltrials.ClinicalTrialsClient
    options:
      members:
        - studies
        - stats
        - request
        - version

The sync twin `ClinicalTrialsSyncClient` mirrors the client method for
method and exports from the same module:
`from bibliofabric.clinicaltrials import ClinicalTrialsSyncClient`.

## Settings

::: bibliofabric.clinicaltrials.ClinicalTrialsSettings
    options:
      members: []

## Resources

Each resource inherits the generic operations from `bibliofabric.Resource`
(`get`, `search`, `iterate`, `collect`, `first`, `count`, `exists`,
`batch_get`). Only the members the client changes or adds are shown here.

::: bibliofabric.clinicaltrials.StudiesResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get
        - exists
        - batch_get
        - metadata
        - search_areas
        - enums
        - download_csv

::: bibliofabric.clinicaltrials.StatsResource
    options:
      members:
        - sizes
        - field_values
        - field_sizes

## Models

The record models users receive: `Study` (with its nested section and
module models under `bibliofabric.clinicaltrials.models`), `FieldNode`,
`SearchDocument`, `EnumInfo`, `GzipStats`, `FieldValuesStats`, `ListSizes`,
and `Version`. The study data model mirrors the upstream OpenAPI document,
including the typed `DateStruct` and `PartialDateStruct` structures.

## Filters

::: bibliofabric.clinicaltrials.StudyFilters
    options:
      members: []

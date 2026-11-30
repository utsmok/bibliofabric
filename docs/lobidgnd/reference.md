---
title: "lobid-gnd API reference"
---

# lobid-gnd API reference

Generated from the source with mkdocstrings. Every name below is importable
from `bibliofabric.lobidgnd`; nested value models stay importable from
`bibliofabric.lobidgnd.models`.

## Client

::: bibliofabric.lobidgnd.LobidGndClient
    options:
      members:
        - authorities
        - reconcile

## Settings

::: bibliofabric.lobidgnd.LobidGndSettings

## Resources

::: bibliofabric.lobidgnd.AuthoritiesResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - batch_get
        - get
        - suggest
        - download_jsonl

::: bibliofabric.lobidgnd.ReconcileResource
    options:
      members:
        - manifest
        - query

## Record models

::: bibliofabric.lobidgnd.GndResource

::: bibliofabric.lobidgnd.IdLabel

::: bibliofabric.lobidgnd.SameAsEntry

::: bibliofabric.lobidgnd.SameAsCollection

::: bibliofabric.lobidgnd.Depiction

::: bibliofabric.lobidgnd.Geometry

::: bibliofabric.lobidgnd.DescribedBy

::: bibliofabric.lobidgnd.GndSuggestion

## Reconciliation models

::: bibliofabric.lobidgnd.ReconcileManifest

::: bibliofabric.lobidgnd.ReconcileQuery

::: bibliofabric.lobidgnd.ReconcileCandidate

::: bibliofabric.lobidgnd.ReconcileQueryResult

::: bibliofabric.lobidgnd.ReconcileResponse

## Filters and helpers

::: bibliofabric.lobidgnd.GndFilter

::: bibliofabric.lobidgnd.iter_gnd_jsonl

::: bibliofabric.lobidgnd.GND_ENTITY_TYPES

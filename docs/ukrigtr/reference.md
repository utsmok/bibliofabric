---
title: "Gateway to Research API reference"
---

# Gateway to Research API reference

Generated from the source with mkdocstrings. Every name below is importable
from `bibliofabric.ukrigtr`; nested value models stay importable from
`bibliofabric.ukrigtr.models`.

## Client

::: bibliofabric.ukrigtr.UkriGtrClient
    options:
      members:
        - v3

## Settings

::: bibliofabric.ukrigtr.UkriGtrSettings

## GTR-3 resources

::: bibliofabric.ukrigtr.GtrV3
    options:
      members:
        - awards
        - persons
        - organisations
        - outcomes
        - metadata

::: bibliofabric.ukrigtr.V3AwardsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get
        - exists
        - outcomes

::: bibliofabric.ukrigtr.V3PersonsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get
        - exists

::: bibliofabric.ukrigtr.V3OrganisationsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get
        - exists

::: bibliofabric.ukrigtr.V3OutcomesResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get
        - exists

::: bibliofabric.ukrigtr.V3AwardFilters

::: bibliofabric.ukrigtr.V3OrganisationFilters

::: bibliofabric.ukrigtr.V3OutcomeFilters

## Sync twins

`UkriGtrSyncClient` and `SyncGtrV3` with `V3AwardsSyncResource`,
`V3PersonsSyncResource`, `V3OrganisationsSyncResource`, and
`V3OutcomesSyncResource` are the generated sync twins of the classes above,
with the same methods without `async` and `await`. See
[Async and sync clients](../guide/async-sync.md).

## GTR-3 models

::: bibliofabric.ukrigtr.V3Award

::: bibliofabric.ukrigtr.V3Person

::: bibliofabric.ukrigtr.V3Organisation

::: bibliofabric.ukrigtr.V3Outcome

::: bibliofabric.ukrigtr.V3Metadata

::: bibliofabric.ukrigtr.V3AwardOutcomes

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
        - projects
        - persons
        - organisations
        - funds
        - outcomes
        - configs

## Settings

::: bibliofabric.ukrigtr.UkriGtrSettings

## Resources

::: bibliofabric.ukrigtr.ProjectsResource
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
        - funds
        - persons
        - organisations
        - outcomes

::: bibliofabric.ukrigtr.PersonsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get
        - exists
        - projects
        - organisations

::: bibliofabric.ukrigtr.OrganisationsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get
        - exists
        - funds
        - persons
        - projects

::: bibliofabric.ukrigtr.FundsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get
        - exists

::: bibliofabric.ukrigtr.OutcomesResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - key_findings
        - impact_summaries
        - publications
        - collaborations
        - intellectual_properties
        - policy_influences
        - products
        - research_materials
        - spin_outs
        - further_fundings
        - disseminations
        - artistic_products
        - software_products
        - exploitations
        - other_research_items
        - research_databases

::: bibliofabric.ukrigtr.OutcomeTypeResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get
        - exists
        - for_project

::: bibliofabric.ukrigtr.ConfigsResource
    options:
      members:
        - get
        - examples

## Sync twins

`UkriGtrSyncClient`, `ProjectsSyncResource`, `PersonsSyncResource`,
`OrganisationsSyncResource`, `FundsSyncResource`, `OutcomesSyncResource`,
`OutcomeTypeSyncResource`, and `ConfigsSyncResource` are the generated sync
twins of the classes above, with the same methods without `async` and
`await`. See [Async and sync clients](../guide/async-sync.md).

## Models

::: bibliofabric.ukrigtr.Project

::: bibliofabric.ukrigtr.Person

::: bibliofabric.ukrigtr.Organisation

::: bibliofabric.ukrigtr.Fund

::: bibliofabric.ukrigtr.Outcome

::: bibliofabric.ukrigtr.Publication

::: bibliofabric.ukrigtr.KeyFinding

::: bibliofabric.ukrigtr.ImpactSummary

::: bibliofabric.ukrigtr.ResourceConfig

## Helpers

::: bibliofabric.ukrigtr.models.GtrLink

::: bibliofabric.ukrigtr.models.Money

::: bibliofabric.ukrigtr.models.TopicCategory

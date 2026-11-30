---
title: NSF Award Search API reference
---

# NSF Award Search API reference

Generated from the source with mkdocstrings. Every name below is importable
from `bibliofabric.nsfawards`; nested value models stay importable from
`bibliofabric.nsfawards.models`.

## Client

::: bibliofabric.nsfawards.NsfAwardsClient
    options:
      members:
        - awards
        - lookups
        - exports

## Settings

::: bibliofabric.nsfawards.NsfAwardsSettings

## Resources

::: bibliofabric.nsfawards.AwardsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - get
        - exists
        - project_outcomes
        - refine

::: bibliofabric.nsfawards.LookupsResource
    options:
      members:
        - org_names
        - states
        - countries
        - instruments
        - congressional_districts
        - principal_investigators
        - institutions
        - programs
        - program_elements
        - program_references

::: bibliofabric.nsfawards.ExportsResource
    options:
      members:
        - list_files
        - download

## Sync twins

`NsfAwardsSyncClient`, `AwardsSyncResource`, `LookupsSyncResource`, and
`ExportsSyncResource` are the generated sync twins of the classes above,
with the same methods without `async` and `await`. See
[Async and sync clients](../guide/async-sync.md).

## Models

::: bibliofabric.nsfawards.Award

::: bibliofabric.nsfawards.AwardFilters

::: bibliofabric.nsfawards.CodeNameMap

::: bibliofabric.nsfawards.CongressionalDistricts

::: bibliofabric.nsfawards.ExportAward

::: bibliofabric.nsfawards.ExportFile

::: bibliofabric.nsfawards.ExportFund

::: bibliofabric.nsfawards.ExportInstitution

::: bibliofabric.nsfawards.ExportObligation

::: bibliofabric.nsfawards.ExportPerformanceSite

::: bibliofabric.nsfawards.ExportPrincipalInvestigator

::: bibliofabric.nsfawards.ExportProgramElement

::: bibliofabric.nsfawards.Institution

::: bibliofabric.nsfawards.JournalArticle

::: bibliofabric.nsfawards.PrincipalInvestigator

::: bibliofabric.nsfawards.Program

::: bibliofabric.nsfawards.ProgramElement

::: bibliofabric.nsfawards.ProgramReference

::: bibliofabric.nsfawards.RefineBucket

::: bibliofabric.nsfawards.RefineResponse

::: bibliofabric.nsfawards.S3FileList

::: bibliofabric.nsfawards.ServiceNotification

## Dialect constants

`NSFAWARDS_DIALECT` declares the paging names of the search route (`offset`,
`rpp`, the 3,000 page-size clamp, and the `offset + rpp <= 10000` window that
`NSFAWARDS_MAX_WINDOW` names). `NSFAWARDS_API_BASE_URL` is
`https://api.nsf.gov/services`. `SORT_FIELDS` lists the `sortKey` values and
`NSFAWARDS_ITERATE_PAGE_SIZE`, `NSFAWARDS_MAX_PAGE_SIZE`, and
`NSFAWARDS_MAX_OFFSET` carry the limits. They are exported for inspection,
not for composition.

## Helpers

::: bibliofabric.nsfawards.iter_export_awards

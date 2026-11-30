---
title: NIH RePORTER API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.nihreporter.NihReporterClient
    options:
      members:
        - projects
        - publications
        - request

The sync twin `NihReporterSyncClient` mirrors the client method for method
and exports from the same module: `from bibliofabric.nihreporter import
NihReporterSyncClient`.

## Settings

::: bibliofabric.nihreporter.NihReporterSettings
    options:
      members: []

## Resources

Each resource inherits the generic operations from `bibliofabric.Resource`
(`search`, `iterate`, `collect`, `first`, `count`, `batch_get`). `get` and
`exists` are disabled on both resources because the API has no
single-record route.

::: bibliofabric.nihreporter.ProjectsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - batch_get

::: bibliofabric.nihreporter.PublicationsResource
    options:
      members:
        - search
        - iterate
        - collect
        - first
        - count
        - batch_get

## Filters

Criteria models for the `filters=` argument of both resources. Array
criteria read as OR inside one key and as AND across keys.

::: bibliofabric.nihreporter.ProjectFilters
    options:
      members: []

::: bibliofabric.nihreporter.PublicationFilters
    options:
      members: []

::: bibliofabric.nihreporter.NameCriteria
    options:
      members: []

::: bibliofabric.nihreporter.AdvancedTextSearch
    options:
      members: []

::: bibliofabric.nihreporter.DateRange
    options:
      members: []

::: bibliofabric.nihreporter.AmountRange
    options:
      members: []

::: bibliofabric.nihreporter.ProjectNumSplit
    options:
      members: []

::: bibliofabric.nihreporter.SpendingCategoriesCriteria
    options:
      members: []

::: bibliofabric.nihreporter.StudySectionCriteria
    options:
      members: []

## Records

::: bibliofabric.nihreporter.Project
    options:
      members:
        - contact_pi

::: bibliofabric.nihreporter.Publication
    options:
      members: []

### Nested record models

::: bibliofabric.nihreporter.Organization
    options:
      members: []

::: bibliofabric.nihreporter.OrganizationType
    options:
      members: []

::: bibliofabric.nihreporter.PrincipalInvestigator
    options:
      members: []

::: bibliofabric.nihreporter.ProgramOfficer
    options:
      members: []

::: bibliofabric.nihreporter.AgencyIc
    options:
      members: []

::: bibliofabric.nihreporter.AgencyIcAdmin
    options:
      members: []

::: bibliofabric.nihreporter.AgencyIcFunding
    options:
      members: []

::: bibliofabric.nihreporter.FullStudySection
    options:
      members: []

::: bibliofabric.nihreporter.GeoLocation
    options:
      members: []

## Dialect constants

`NIHREPORTER_DIALECT` and `PROJECTS_DIALECT` declare the paging names of the
two routes (`limit`, `offset`, the 500 page-size cap, and the 9,999 and
14,999 offset caps). `NIHREPORTER_API_BASE_URL` is
`https://api.reporter.nih.gov/v2`. They are exported for inspection, not for
composition.

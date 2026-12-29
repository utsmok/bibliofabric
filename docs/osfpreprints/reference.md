---
title: OSF Preprints API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.osfpreprints.OsfPreprintsClient
    options:
      members:
        - projects
        - preprints
        - providers

The sync twin `OsfPreprintsSyncClient` mirrors the client method for
method and exports from the same module: `from bibliofabric.osfpreprints
import OsfPreprintsSyncClient`.

## Settings

::: bibliofabric.osfpreprints.OsfPreprintsSettings
    options:
      members: []

## Resources

Each resource inherits the generic operations from `bibliofabric.Resource`
(`get`, `exists`, `search`, `iterate`, `collect`, `first`, `count`;
`batch_get` is disabled on the sub-resource clients). Only the members that
OSF changes or adds are shown here.

### Projects

`ProjectsResource` wraps no list route and exposes `get()` and `files()`
only; `osf_guid()` reads the GUID both methods take.

::: bibliofabric.osfpreprints.ProjectsResource
    options:
      members:
        - get
        - files

::: bibliofabric.osfpreprints.osf_guid
    options:
      members: []

### Preprints

::: bibliofabric.osfpreprints.PreprintsResource
    options:
      members:
        - files
        - storage_files
        - citation
        - styled_citation
        - contributors
        - bibliographic_contributors
        - identifiers
        - subjects
        - versions
        - institutions
        - review_actions

### Preprint providers

::: bibliofabric.osfpreprints.ProvidersResource
    options:
      members:
        - preprints
        - citation_styles
        - licenses
        - subjects
        - highlighted_subjects
        - taxonomies
        - highlighted_taxonomies
        - moderators
        - subscriptions
        - withdraw_requests

## Filters

::: bibliofabric.osfpreprints.PreprintFilters
    options:
      members: []

::: bibliofabric.osfpreprints.ProviderFilters
    options:
      members: []

## Models

Record models the client returns; every attribute is optional, and
attributes the API adds stay available as extras.

::: bibliofabric.osfpreprints.OsfPreprint
    options:
      members:
        - provider_id
        - primary_file_id
        - node_id
        - html_url

::: bibliofabric.osfpreprints.OsfPreprintProvider
    options:
      members: []

::: bibliofabric.osfpreprints.Project
    options:
      members:
        - parent_id
        - root_id
        - html_url

::: bibliofabric.osfpreprints.OsfFile
    options:
      members: []

::: bibliofabric.osfpreprints.OsfCitation
    options:
      members: []

::: bibliofabric.osfpreprints.OsfStyledCitation
    options:
      members: []

::: bibliofabric.osfpreprints.OsfContributor
    options:
      members:
        - user_id

::: bibliofabric.osfpreprints.OsfSubject
    options:
      members:
        - parent_id

::: bibliofabric.osfpreprints.OsfTaxonomy
    options:
      members: []

::: bibliofabric.osfpreprints.OsfLicense
    options:
      members: []

::: bibliofabric.osfpreprints.OsfCitationStyle
    options:
      members: []

::: bibliofabric.osfpreprints.OsfIdentifier
    options:
      members: []

::: bibliofabric.osfpreprints.OsfInstitution
    options:
      members: []

::: bibliofabric.osfpreprints.OsfReviewAction
    options:
      members: []

::: bibliofabric.osfpreprints.OsfModerator
    options:
      members: []

::: bibliofabric.osfpreprints.OsfSubscription
    options:
      members: []

::: bibliofabric.osfpreprints.OsfWithdrawRequest
    options:
      members: []

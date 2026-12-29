---
title: Figshare API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.figshare.FigshareClient
    options:
      members:
        - articles
        - collections
        - projects
        - categories
        - licenses
        - item_types
        - altmetric_institutions
        - institutions
        - request

The sync twin `FigshareSyncClient` mirrors the client method for method
and exports from the same module: `from bibliofabric.figshare import
FigshareSyncClient`.

## Settings

::: bibliofabric.figshare.FigshareSettings
    options:
      members: []

## Resources

Each resource inherits the generic operations from `bibliofabric.Resource`
(`get`, `search`, `iterate`, `collect`, `first`). Only the members that
Figshare changes or adds are shown here.

::: bibliofabric.figshare.ArticlesResource
    options:
      members:
        - latest
        - versions
        - version
        - files
        - file
        - download
        - download_version
        - download_file
        - version_files
        - embargo
        - confidentiality

::: bibliofabric.figshare.CollectionsResource
    options:
      members:
        - articles
        - versions
        - version

::: bibliofabric.figshare.ProjectsResource
    options:
      members:
        - articles

::: bibliofabric.figshare.CategoriesResource
    options:
      members:
        - list_all
        - search
        - iterate
        - collect

::: bibliofabric.figshare.LicensesResource
    options:
      members:
        - list_all

::: bibliofabric.figshare.ItemTypesResource
    options:
      members:
        - list_all

::: bibliofabric.figshare.AltmetricInstitutionsResource
    options:
      members:
        - list_all

::: bibliofabric.figshare.InstitutionsResource
    options:
      members:
        - filter_by

## Models

::: bibliofabric.figshare.FigshareArticle
    options:
      members: []

::: bibliofabric.figshare.FigshareCollection
    options:
      members: []

::: bibliofabric.figshare.FigshareProject
    options:
      members: []

::: bibliofabric.figshare.FigshareFile
    options:
      members: []

## Filters and helpers

::: bibliofabric.figshare.ArticlesFilter
    options:
      members: []

::: bibliofabric.figshare.CollectionsFilter
    options:
      members: []

::: bibliofabric.figshare.ProjectsFilter
    options:
      members: []

::: bibliofabric.figshare.normalize_id

::: bibliofabric.figshare.doi_of

::: bibliofabric.figshare.is_figshare_doi

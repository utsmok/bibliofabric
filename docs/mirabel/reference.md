---
title: "Mir@bel API reference"
---

# API reference

Generated from the source with mkdocstrings. Every path below is the public
import path; private plumbing stays out of the pages. The sync twins mirror
every async resource under the suffixed name (`TitresSyncResource`,
`MirabelSyncClient`, and so on); their pages are identical, so they are not
listed again here.

## Client

::: bibliofabric.mirabel.MirabelClient
    options:
      heading_level: 3
      show_source: false
      members:
        - titres
        - revues
        - editeurs
        - acces
        - themes
        - mes
        - request

## Settings

::: bibliofabric.mirabel.MirabelSettings
    options:
      heading_level: 3
      show_source: false
      members:
        - max_requests_per_second
        - max_concurrency
        - partner_key

## Resources

::: bibliofabric.mirabel.TitresResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.mirabel.RevuesResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.mirabel.EditeursResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.mirabel.AccesResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.mirabel.ThemesResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.mirabel.MesResource
    options:
      heading_level: 3
      show_source: false

## Models

::: bibliofabric.mirabel.Titre
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.mirabel.Revue
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.mirabel.Editeur
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.mirabel.EditeurDetail
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.mirabel.Acces
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.mirabel.Theme
    options:
      heading_level: 3
      show_source: false

## Filter models

::: bibliofabric.mirabel.TitreFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.mirabel.AccesRevueFilters
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.mirabel.AccesTitreFilters
    options:
      heading_level: 3
      show_source: false

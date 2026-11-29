---
title: Wikidata API reference
---

# API reference

Generated from the source with mkdocstrings. Every path below is the public import path; private plumbing stays out of the pages. The sync twins mirror every async resource under the suffixed name (`EntitiesSyncResource`, `ClaimsSyncResource`, and so on); their pages are identical, so they are not listed again here.

## Client

::: bibliofabric.wikidata.WikidataClient
    options:
      heading_level: 3
      show_source: false
      members:
        - entities
        - claims
        - sitelinks
        - items
        - properties
        - statements
        - entity_data
        - lexemes
        - utilities
        - sparql
        - request

## Settings

::: bibliofabric.wikidata.WikidataSettings
    options:
      heading_level: 3
      show_source: false

## Resources

The `entities` resource composes a get view (`wbgetentities`) and a search view (`wbsearchentities`) and exposes both verb families on one object; `count()` raises `ConfigurationError` because search answers carry no total.

::: bibliofabric.wikidata.EntitiesResource
    options:
      heading_level: 3
      show_source: false
      members:
        - get
        - exists
        - batch_get
        - iterate_ids
        - search
        - iterate
        - collect
        - first
        - count

::: bibliofabric.wikidata.ClaimsResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.SitelinksResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.ItemsResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.PropertiesResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.StatementsResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.EntityDataResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.LexemesResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.UtilitiesResource
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.SparqlResource
    options:
      heading_level: 3
      show_source: false

## Models

::: bibliofabric.wikidata.Entity
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.EntitySearchResult
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.Claim
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.Snak
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.EntityDataResult
    options:
      heading_level: 3
      show_source: false

::: bibliofabric.wikidata.RestSearchResult
    options:
      heading_level: 3
      show_source: false

## Helpers

::: bibliofabric.wikidata.normalize_wikidata_id
    options:
      heading_level: 3
      show_source: false

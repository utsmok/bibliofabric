---
title: DOI System API reference
---

Generated from the source with mkdocstrings. Everything below imports from
`bibliofabric.doi`.

## Client

::: bibliofabric.doi.DoiClient
    options:
      members:
        - agencies
        - agency
        - handle
        - landing_url
        - resolve
        - locations
        - text
        - csl
        - datacite
        - schema_org
        - citation
        - citations
        - raw

Every member above also exists on `DoiSyncClient`, the synchronous twin;
see [Async and sync clients](../guide/async-sync.md).

## Settings

::: bibliofabric.doi.DoiSettings
    options:
      members: []

## Models

The models are plain Pydantic classes with aliases for the wire names
(`DOI`, `RA`, `responseCode`, `URL`, `container-title`, and the JSON-LD
`@`-keys), so both attribute styles read and build a model.

::: bibliofabric.doi.AgencyAnswer
    options:
      members: []

::: bibliofabric.doi.HandleRecord
    options:
      members: []

::: bibliofabric.doi.HandleValue
    options:
      members: []

::: bibliofabric.doi.HandleValueData
    options:
      members: []

::: bibliofabric.doi.HandleAdminValue
    options:
      members: []

::: bibliofabric.doi.CslItem
    options:
      members: []

::: bibliofabric.doi.DataciteRecord
    options:
      members: []

::: bibliofabric.doi.SchemaOrgThing
    options:
      members: []

::: bibliofabric.doi.RedirectLocation
    options:
      members: []

## Helpers

The media type constants `CSL_JSON`, `DATACITE_JSON`, `DATACITE_XML`,
`SCHEMAORG_JSONLD`, `UNIXREF_XML`, `UNIXSD_XML`, `ONIX_DOI_XML`, `BIBTEX`,
`RIS`, `BIBLIOGRAPHY`, `RDF_XML`, `TURTLE`, and the tuples
`JSON_MEDIA_TYPES`, `AGENCY_SUPPORT`, and `MEDIA_TYPES` all export from
`bibliofabric.doi`; the [metadata page](metadata.md#the-media-type-catalog)
tabulates them.

::: bibliofabric.doi.normalize_doi
    options:
      members: []

::: bibliofabric.doi.strip_doi_form
    options:
      members: []

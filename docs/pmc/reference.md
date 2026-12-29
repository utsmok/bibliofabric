---
title: PMC API reference
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.pmc.PmcClient
    options:
      members:
        - articles
        - opendata
        - opendata_base_url
        - request

The sync twin `PmcSyncClient` mirrors the client method for method and
exports from the same module: `from bibliofabric.pmc import PmcSyncClient`.

## Settings

::: bibliofabric.pmc.PmcSettings
    options:
      members: []

## Resources

`ArticlesResource` inherits `get`, `exists`, and `batch_get` from
`bibliofabric.Resource` and changes their signatures; `search`, `iterate`,
`collect`, `first`, and `count` raise `ConfigurationError`.

::: bibliofabric.pmc.ArticlesResource
    options:
      members:
        - get
        - exists
        - batch_get
        - last_warnings

`OpenDataResource` is not a `Resource` subclass: the bucket has no route per
id. It is a small class with four methods.

::: bibliofabric.pmc.OpenDataResource
    options:
      members:
        - versions
        - objects
        - manifest
        - download

## Models

The models live in `bibliofabric.pmc.models` and are re-exported from the
top-level package. They are plain Pydantic models with `extra="allow"`.

::: bibliofabric.pmc.models.ArticleIds
    options:
      members:
        - current_version

::: bibliofabric.pmc.models.ArticleVersion
    options:
      members: []

::: bibliofabric.pmc.models.ArticleManifest
    options:
      members:
        - versioned_pmcid

::: bibliofabric.pmc.models.ObjectInfo
    options:
      members:
        - name
        - md5

## Helpers

The module constants `DEFAULT_IDCONV_BASE_URL`, `LEGACY_IDCONV_BASE_URL`,
`IDCONV_MAX_IDS`, `IDCONV_ID_TYPES`, `DEFAULT_OPENDATA_BASE_URL`,
`OPENDATA_BUCKET`, `S3_XML_NAMESPACE`, and `IDCONV_DIALECT` live in
`bibliofabric.pmc.dialect`. `IDCONV_MAX_IDS` is exported from the
top-level package.

::: bibliofabric.pmc.detect_id_type
    options:
      members: []

::: bibliofabric.pmc.normalize_id
    options:
      members: []

::: bibliofabric.pmc.pmcid_number
    options:
      members: []

::: bibliofabric.pmc.split_object_source
    options:
      members: []

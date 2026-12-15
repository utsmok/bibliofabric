---
title: "OLS API reference"
---

Generated from the source with mkdocstrings.

## Client

::: bibliofabric.ols.OlsClient
    options:
      members:
        - search
        - select
        - terms

The sync twin `OlsSyncClient` mirrors the client methods and
exports from the same module: `from bibliofabric.ols import OlsSyncClient`.

## Settings

::: bibliofabric.ols.OlsSettings
    options:
      members: []

## Resources

`TermsResource` reads single ontology terms. There is no list
operations resource: the OLS routes the client covers are search and
select on the client itself.

::: bibliofabric.ols.TermsResource
    options:
      members:
        - get

## Models

The models live in `bibliofabric.ols.models` and are re-exported from
the top-level package. They are plain Pydantic models with
`extra="allow"`; every field is optional.

::: bibliofabric.ols.models.OlsTerm
    options:
      members: []

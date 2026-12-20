---
title: OA Forward API reference
---

# OA Forward API reference

Generated from the source with mkdocstrings. Every name below is importable
from `bibliofabric.oaforward`.

## Client

::: bibliofabric.oaforward.OaForwardClient
    options:
      members:
        - agreements

## Settings

::: bibliofabric.oaforward.OaForwardSettings

## Resources

::: bibliofabric.oaforward.AgreementsResource
    options:
      members:
        - fetch
        - list
        - download

## Sync twins

`OaForwardSyncClient` and `AgreementsSyncResource` are the generated sync
twins of the classes above, with the same methods without `async` and
`await`. See [Async and sync clients](../guide/async-sync.md).

## Models

::: bibliofabric.oaforward.OaForwardAgreement

::: bibliofabric.oaforward.OaForwardRegistry

## CSV reader

::: bibliofabric.oaforward.iter_registry_rows

## Constants

::: bibliofabric.oaforward.OAFORWARD_BASE_URL

::: bibliofabric.oaforward.OAFORWARD_REGISTRY_URL

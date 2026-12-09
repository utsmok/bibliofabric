---
title: JCT API reference
---

# JCT API reference

Generated from the source with mkdocstrings. Every name below is importable
from `bibliofabric.jct`.

## Client

::: bibliofabric.jct.JctClient
    options:
      members:
        - agreements
        - sheets

## Settings

::: bibliofabric.jct.JctSettings

## Resources

::: bibliofabric.jct.AgreementsResource
    options:
      members:
        - list
        - download

::: bibliofabric.jct.SheetsResource
    options:
      members:
        - fetch
        - download

## Sync twins

`JctSyncClient`, `AgreementsSyncResource`, and `SheetsSyncResource` are the
generated sync twins of the classes above, with the same methods without
`async` and `await`. See [Async and sync clients](../guide/async-sync.md).

## Models

::: bibliofabric.jct.AgreementIndexEntry

::: bibliofabric.jct.AgreementSheet

::: bibliofabric.jct.AgreementSheetRow

## CSV readers

::: bibliofabric.jct.iter_index_rows

::: bibliofabric.jct.iter_sheet_rows

## Constants

::: bibliofabric.jct.JCT_API_BASE_URL

::: bibliofabric.jct.JCT_INDEX_URL

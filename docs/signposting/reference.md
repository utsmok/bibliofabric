---
title: Signposting API reference
---

Generated from the source with mkdocstrings. Everything below imports from
`bibliofabric.signposting`.

## Client

::: bibliofabric.signposting.SignpostingClient
    options:
      members:
        - resolve
        - resolve_doi

Every member above also exists on `SignpostingSyncClient`, the synchronous
twin; see [Async and sync clients](../guide/async-sync.md).

## Settings

::: bibliofabric.signposting.SignpostingSettings
    options:
      members: []

## Models

::: bibliofabric.signposting.SignpostingResult
    options:
      members:
        - by_rel

::: bibliofabric.signposting.SignpostingLink
    options:
      members: []

::: bibliofabric.signposting.SignpostingLinkset
    options:
      members: []

::: bibliofabric.signposting.SignpostingLinksetGroup
    options:
      members:
        - by_rel

## Helpers

::: bibliofabric.signposting.parse_links

::: bibliofabric.signposting.link_urls

::: bibliofabric.signposting.linkset_from_links

::: bibliofabric.signposting.normalize_doi

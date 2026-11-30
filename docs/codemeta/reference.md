---
title: CodeMeta and CFF parser reference
---

Generated from the source with mkdocstrings.

## Parsers

::: bibliofabric.codemeta.parse.parse_codemeta

::: bibliofabric.codemeta.parse.parse_codemeta_file

::: bibliofabric.codemeta.parse.parse_cff

::: bibliofabric.codemeta.parse.parse_cff_file

All four are re-exported from `bibliofabric.codemeta`. Every failure raises
`bibliofabric.ValidationError`, which carries the raw document in `raw`.

There is no client class: the parsers read local files and text only, and
no HTTP base URL exists.

## CodeMeta models

::: bibliofabric.codemeta.CodemetaRecord

::: bibliofabric.codemeta.CodemetaAgent

::: bibliofabric.codemeta.CodemetaCreativeWork

`CodemetaRecord` uses `extra="forbid"`, so a key outside the CodeMeta
vocabulary raises; `CodemetaAgent` and `CodemetaCreativeWork` use
`extra="allow"` because their properties come from schema.org. The term
constants `RECORD_TYPES` and `AGENT_TYPES` list the accepted `@type`
values.

## CFF models

::: bibliofabric.codemeta.CffRecord

::: bibliofabric.codemeta.CffReference

::: bibliofabric.codemeta.CffPerson

::: bibliofabric.codemeta.CffEntity

::: bibliofabric.codemeta.CffIdentifier

The CFF models follow the 1.2.0 schema: `extra="forbid"` everywhere, and
`CffRecord` requires `cff-version`, `title`, `message`, and `authors`.
`CffActor` is the `CffPerson | CffEntity` union the author, contact, and
editor lists carry.

---
title: "ISSN Portal API reference"
---

# Reference

Classes, methods, and models of `bibliofabric.issn`. All names are importable from
the package top level.

## IssnClient

The async client. `IssnSyncClient` exposes the same API synchronously.

| Member | Kind | Purpose |
|---|---|---|
| `records` | property | `RecordsResource` for `/resource/ISSN/{issn}` |
| `issn_l` | property | `IssnLResource` for `/resource/ISSN-L/{issn}` |
| `ltwa` | property | `LtwaResource` for the LTWA table |

Constructor arguments: `settings` (an `IssnSettings`; built from the
environment and a local `.env` file when omitted), a
keyword-only `mailto` contact address for the `User-Agent` (wins over the
`mailto` value of `settings`), a `base_url` override for tests, and an
optional caller-owned `http_client`.

## RecordsResource and IssnLResource

Both share the same shape; the model differs.

| Method | Returns | Notes |
|---|---|---|
| `get(id)` | `IssnRecord` or `IssnLRecord` | Typed model; `record.raw` holds the node |
| `raw(id)` | `dict` | The untouched JSON-LD node |
| `exists(id)` | `bool` | `GET` based; `False` on 404 |

The Portal has no list routes for the ISSN-L resource, so its inherited
`search`, `iterate`, `collect`, `first`, and `count` methods raise
`ConfigurationError` naming the `client.records` method that works instead,
and `batch_get` raises `ConfigurationError`. Both happen before any HTTP
call. `client.records` composes the JSON-LD node route with the Portal HTML
search: its `search`, `iterate`, `collect`, `first`, and `count` work, and
its `batch_get` raises `ConfigurationError` because the Portal has no batch
route.

`IssnLResource.download_table(dest)` streams the public ISSN-L table zip to
`dest` and returns the path. It writes a temporary file next to `dest` and
moves it into place at the end, so that an interrupted download leaves no
partial file, and it follows a client `base_url` override.

`IssnLResource.get`, `raw`, and `exists` accept the ISSN-L value or any ISSN
of the cluster; a member ISSN resolves through the record route (one extra
request) because the Portal serves the route only under the ISSN-L value.

Identifiers normalize through `require_issn`; invalid values raise
`ConfigurationError` without a request, unregistered values raise
`NotFoundError`. A node the models cannot read raises `ValidationError`
with the request and response attached.

## RecordsResource (search half)

The `client.records` search verbs scrape the Portal HTML result page; see
the [search page](search.md) for parameters.

| Method | Returns | Notes |
|---|---|---|
| `search(query, ...)` | `Page` of `SearchHit` | One page; `page.meta["page_size"]` echoes the request |
| `iterate(query, ...)` | async iterator of `SearchHit` | Walks pages; stops at `limit`, an empty page, or the total |
| `collect(query, ...)` | list of `SearchHit` | `iterate()` with a bound |
| `first(query, ...)` | `SearchHit` or `None` | One request for a page of 20 hits |
| `count(query, ...)` | `int` | The `data-hits` total; raises `ConfigurationError` when the page carries none |
| `batch_get` | raises | `ConfigurationError`; use `get()` per ISSN |

## LtwaResource

| Method | Returns | Notes |
|---|---|---|
| `search(...)` | `Page` of `LtwaEntry` | One table page; `meta` echoes `page_size`, `sort`, `order`; `total` is `None` |
| `iterate(...)` | async iterator of `LtwaEntry` | Walks pages; stops on the first empty page |
| `collect(...)` | list of `LtwaEntry` | `iterate()` with a bound |
| `first(...)` | `LtwaEntry` or `None` | One request for a page of 20 rows |
| `count`, `batch_get` | raise | `ConfigurationError`; the table carries no total and no record route |

## Models

- `IssnRecord`: one ISSN record node. Properties `title` (flattened main
  title, falling back to the key title), `issn`, `issn_l`, `key_title`;
  fields for titles (`title_variants` holds the raw variants), identifiers,
  cluster membership, provenance, `url`, and the cancelled and incorrect
  ISSN lists. Extra keys stay reachable, `raw` holds the node.
- `IssnLRecord`: one ISSN-L node with `hasPart` entries (`HasPart`:
  `format`, `id`, `identifier`) and the `issn_l` property.
- `IssnRecord.medium` and `HasPart.medium` return the text after the
  `medium:` prefix of the `format` field.
- `SearchHit`: `issn`, `issn_l`, `issn_h`, `title`, `detail_path`,
  `medium`, `medium_label`, `country`, `country_label`, `category`,
  `category_label`, `cancelled_issns`, `other_media`.
- `OtherMedium`: `label`, `href`.
- `LtwaEntry`: `word`, `abbreviation`, `language`.
- `IdentifiedBy`, `LangString`, `TitleValue`, `IsPartOf`,
  `RecordProvenance`, `GenerationActivity`, `RecordAttribution`: the nested
  node models of a record.

## Helpers

| Name | Purpose |
|---|---|
| `is_valid_issn(value)` | Modulo 11 check digit validation (ASCII digits only) |
| `require_issn(value)` | Normalize to the hyphenated form or raise `ConfigurationError` |
| `parse_issn_record(node, response=)` | Validate one record node, setting `raw`; errors carry the response |
| `parse_issn_l(node, response=)` | Validate one ISSN-L node, setting `raw`; errors carry the response |
| `record_issn(record)` | Normalized ISSN of a record, or raise `ValidationError` |
| `parse_search_page(html, response=)` | Parse one search result page into `(hits, total)`; a missing container raises `APIError` |
| `parse_ltwa_page(html)` | Parse one LTWA table page |
| `IssnSettings` | Settings with the `ISSN_` prefix |
| `ISSN_L_TABLE_URL` | Default URL of the public ISSN-L table zip |
| `iter_issn_to_issn_l(zip_path)` | Stream `IssnLink(issn, issn_l, medium)` rows from the ISSN-L table |
| `iter_issn_l_clusters(zip_path)` | Stream `(issn_l, issns)` pairs from the ISSN-L table |

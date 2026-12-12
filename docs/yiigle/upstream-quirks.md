---
title: "Yiigle upstream quirks"
---

# Yiigle upstream quirks

The platform publishes no API contract. Every fact on this page comes from
probing the live endpoint on 12 December 2026 and from reading the source
adapter of PaperSeek, which searches the same endpoint.

## The endpoint

- One route serves articles: `POST
  https://www.yiigle.com/apiVue/search/searchList`. The body is JSON with
  `searchType: "pt"` (publications), `page` (1-based), `pageSize`,
  `queryString`, `searchText` (a mirror of `queryString`), and
  `isAggregations: "N"`.
- With `isAggregations: "Y"` the route answers an empty `infos` list and
  an `aggregations` map keyed `<field>_terms` (for example
  `docType_terms`, `artPubYear_terms`, `journalCn_terms`), each a
  term-to-count map. That is the only way to read facets.
- The answer is `{"code": 200, "message": "操作成功", "data": {"result":
  {"searchTotal", "infos", "aggregations"}}}`.
- A `pageSize` of 100 was honored in full (100 rows returned). The site's
  own pages request at most 50; the client caps at the verified 100.

## Queries

- The engine ANDs the whitespace-separated words of `queryString` across
  title, abstract, and keywords. There are no field codes, no operators,
  and no wildcard or phrase syntax: the word `OR` in a query is searched
  as a word.
- A Boolean query therefore needs reduction before it is sent:
  `search_terms` keeps the first alternative of each parenthesized group,
  drops alternatives after `OR` and terms after `NOT`, and keeps bare
  words. The engine never sees a word the user did not mean to AND.
- An empty query is rejected client-side; the endpoint answers a valid
  empty page for words that match nothing.

## Records

- A row carries about one hundred and thirty keys. Scoring
  (`score`), personalization (`recommend`), and paywall bookkeeping
  (`price`, `favorablePrice`) stay in `model_extra`.
- Titles and abstracts arrive with newlines and occasional HTML entities;
  highlight copies live in the separate `hightlights` map (sic), not in
  the record fields. The model keeps the plain fields as written.
- `authors` (`authorNames` in the wire) is a list of display names. The
  parallel `authors` list of the wire, `author_ids` in the model, holds
  the same names joined to Yiigle author ids with `|`
  (`于德华|CAID90196946`).
- The ISSN slot answers `null`, and sometimes the literal string
  `"None"`; the export adapter leaves the ISSN unset for both.
- `citationNum` is the Yiigle citation count, not a Crossref or WoS
  count; `citationFactor` rides alongside it as `impact_factor`.
- The article page is `https://rs.yiigle.com/cmaid/{artId}`; the rows
  carry the same address in `artUrl`.

## Access

- No credentials, no CAPTCHA, no rate-limit headers. A plain HTTP client
  with a browser `User-Agent` reads the route.
- The site serves article metadata openly, but full texts are
  subscription content; keep the pacing defaults and metadata-only
  requests.

---
title: "DataCite upstream quirks"
---

# DataCite REST API upstream quirks

The facts below describe the live API at
`https://api.datacite.org`. They shape choices in this
client, and the upstream documentation does not always state them.

## Paging

- The default is numbered paging with `page[number]` and `page[size]`.
  `page[size]` accepts 1 to 1000; 1001 clamps down to 1000, and the
  response reports the applied size: `links.next` carries
  `page[size]=1000` and `meta.totalPages` counts 1000-record pages, while
  `links.self` echoes the requested value (checked 2026-12-06 with
  `page[size]=10000`, which answered 1000 records).
- Numbered paging can only reach the first 10,000 records of a query.
  Beyond that, DataCite answers with the last reachable page again
  (HTTP 200; `page[number]=11` at `page[size]=1000`
  answers with `meta.page` 10), so the client raises
  `ConfigurationError` instead of handing back the wrong page. Cursor
  paging is the way past the limit.
- Cursor paging starts at `page[cursor]=1`. The `links.next` field of the
  response carries the encoded next cursor; following it walks the whole
  result set.
- A cursor walk always sorts by `created` ascending, whatever `sort` says.
- The client uses numbered paging for `search()` and cursor paging for
  `iterate()` and `collect()`; `count()` and single-record requests work
  over either mode.

## Query syntax

- Full-text search uses `query=` and matches indexed metadata. Filters
  are one query parameter per criterion, not one `filter` object:
  `client-id=`, `provider-id=`, `consortium-id=`, `prefix=`,
  `schema-version=`, `state=`, `affiliation-id=`, `affiliation-country=`,
  `funded-by=`, `resource-type-id=`, `created=`, `registered=`,
  `published=`, and `has-views=` among others.
- A typo in a filter is silently ignored and yields an unfiltered
  result, not an error.
- List values join with commas and mean OR; different keys mean AND.
- Combined filter choices can select nothing silently:
  `query=arxiv` on `/repositories` matches one record, and adding
  `year=2024` or `certificate=...` to the same query returns zero
  records with HTTP 200.
- `sort` accepts `relevance`, `name`, `created`, `updated`, `published`,
  `view-count`, `download-count`, `citation-count`, and `title`, each
  reversible with a leading `-`. Sorting by `publicationYear` is silently
  ignored.
- Sparse fieldsets use route-named parameters such as
  `fields[dois]=doi,titles`. `fields[dois]` honors some attribute names
  (`doi`, `titles`, `publicationYear`, `publisher`, `schemaVersion`) and
  silently drops others, among them `resourceTypeGeneral`; even
  `fields[dois]=resourceTypeGeneral` returns empty attributes. Do not
  rely on sparse fieldsets for the general resource type.
- The response envelope no longer carries facet counts. The
  `meta` of a `/dois` query holds only `total`, `page`, and `totalPages`;
  the events route keeps breakdowns under `meta` instead (see below).
- A quoted value in `query=` matches one spelling of the stored text.
  Both spellings of an article DOI occur: checked on 2026-12-28, the bare
  spelling of `10.1371/journal.pone.0185809` answered 60 records and the
  URL spelling 0, while two records store `10.2139/ssrn.7445040` as
  `https://doi.org/10.2139/ssrn.7445040` (`relatedIdentifierType` `URL`)
  and the URL spelling finds them. Case does not matter:
  `10.2139/SSRN.7445040` answered the same two records.
  `by_related_identifier()` asks for both spellings.
- One article can appear in many deposits, and one deposit can name many
  articles. The 60 records that name `10.1371/journal.pone.0185809` each
  name at least three related identifiers, and 52 of them are figshare
  papers whose reference list carries the article. A hit of the reverse
  query is not proof that a record is the article's data; read the
  `relationType` of the entry that names the article.

## Attributes DataCite trims or varies

- Older records carry affiliations as bare strings; the models wrap those
  as `{"name": ...}`.
- `publisher` can be a string or an object with `name`,
  `publisherIdentifier`, and scheme fields.
- `metadataVersion` is a number on current records and a string on old
  ones.
- Affiliation identifiers, publisher identifiers, and registration-agency
  details are omitted unless the request passes `affiliation=true`,
  `publisher=true`, or `detail=true`. `detail=true` also adds `xml`, the
  `*OverTime` series, and relationship counts.
- The JSON:API `type` of a DOI record is `dois`, and relationship names
  use `client`, `provider`, `media`, and `repository`.

## Routes that behave differently than documented

- `GET /dois/{id}/views`, `/downloads`, and `/url` return 404. They
  belong to the login-only MDS and Usage Reports APIs, not the REST API.
  The client does not wrap them; use the DOI attributes or `events`
  instead.
- `GET /dois/{id}/media` returns 404 anonymously, and an
  `Accept: application/vnd.api+json` request answers with an empty
  `data: []`, so it is useless without a login and is not wrapped.
- `GET /prefixes/totals` answers `204 No Content` without a `client-id`
  parameter and a JSON array with one entry per prefix with it.
  `prefixes.totals()` therefore requires a client id.
- `/clients/totals` and `/providers/totals` are public but are bare JSON
  arrays of `{id, title, count, temporal, states}` entries, not JSON:API
  envelopes, and they are unpaged. The provider answer holds
  1,633 entries.
- `/repositories` is an alias of `/clients` that serves every account,
  periodicals included: `repositories.get()` returns
  periodical accounts too (`RHTQ.RJXPKL`). Ids match `/clients` ids.
- `/client-prefixes` and `/provider-prefixes` records carry only
  `createdAt` and `updatedAt`; prefix, client, and provider are
  relationships.
- `/events` records use hyphenated attribute names (`subj-id`,
  `relation-type-id`, `citation-type`). The spec text spells the date
  `occured-at` without the first r, and old records carry that form; the
  model types only the `occurred-at` spelling in `occurred_at`, and a
  `occured-at` value lands in `model_extra` (see the parsing tests).
- The `meta` of an `/events` query holds no `citation-count` and no
  `facets`; it holds `total`, `total-pages`, and grouped breakdowns named
  `sources`, `occurred`, `relation-types`, `citation-types`,
  `registrants`, and `prefixes`.
- The unfiltered `/events` route stalls for tens of seconds; filter it
  (for example `doi=`) and it answers in seconds.
- `HEAD /dois/{id}` works and returns 200, so the framework default
  `exists()` needs no override.
- Unknown DOI ids return 404 with a JSON:API errors body.

## GraphQL API

- `POST /graphql` answers without a login, with the
  `Accept: application/vnd.api+json` header that the client sends on
  every request.
- A rejected query (an unknown field, a wrong argument type) answers 400
  with an `errors` list. A field that fails (a record that does not
  exist) answers 200 with an `errors` list and `data: null`. The client
  raises `APIError` for both and attaches the body.
- Introspection is open: `__schema` lists 69 fields of the `Query` type.
  The `id` argument of `work` has
  the type `ID!`.
- DataCite retires the GraphQL API in July 2027 (support portal
  announcement).
- The support portal has no page for the GraphQL API. The
  endpoint and its schema are the reference.

## Traffic limits

- No rate-limit headers are sent. DataCite documents 500 requests per
  5 minutes for anonymous callers and 1000 for callers that send an email
  address in the `User-Agent`. This client paces itself at 1.5 requests per
  second, or 3 with `mailto` set.
- `api.datacite.org` serves neither the swagger UI nor an OpenAPI
  document; the machine-readable reference lives in the DataCite support
  portal.

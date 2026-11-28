# Changelog

All notable changes to dataphora are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Initial client for the DataCite REST API: `DataphoraClient` with the
  `dois` resource (get, exists, search, iterate, collect, first, count,
  per-DOI activities), `activities`, `clients`, `client_prefixes`,
  `providers`, `provider_prefixes`, `repositories`, `prefixes`, and
  `events` resources, plus `totals()` statistics helpers on clients,
  providers, and prefixes.
- `graphql` resource (`client.graphql.query()`) for the public GraphQL
  API: one `POST /graphql` per query, the `data` object back as plain
  dictionaries, and `APIError` with the `errors` list attached.
- Generated sync twin: `DataphoraSyncClient` and one `*SyncClient`
  class per resource.
- Pydantic models for DOI records, client accounts, providers,
  repositories, prefixes, prefix assignments, events, and activities.
  Every model flattens the JSON:API envelope and keeps unknown fields.
- Filter models for the `/dois`, `/clients`, `/providers`,
  `/repositories`, `/prefixes`, `/client-prefixes`, and `/events` routes,
  dumped to the upstream hyphenated parameter names.
- `heartbeat()`, and `activities()` on clients and providers for the
  provenance activities of one account.
- `totals()` filters: `provider_id` and `state` on clients, `state` on
  providers, and the required `client_id` on prefixes (the route answers
  `204 No Content` without it).
- Numbered pages that start below page 1 or reach past record 10,000 raise
  `ConfigurationError`, because DataCite answers them with the wrong page.
  `iterate()` and `cursor=` read deeper results.
- `batch_get()` is disabled, because DataCite has no route that reads
  several records by id.

### Changed

- `clients.dois()`, `providers.dois()`, `repositories.dois()`, and
  `prefixes.dois()` accept `filters=` (a `DoiFilters` model or a mapping)
  next to the scoped id instead of raising `TypeError`, and reject a blank
  id before sending. A `filters` entry with the scoping name
  (`client-id`, `provider-id`, or `prefix`) loses to the id.
- `PrefixesClient.totals()` rejects a blank `client_id` with
  `ConfigurationError` before sending, because the route answers
  `204 No Content` without the parameter; a `204` answer reads as no
  entries.
- `dois.activities()` pages from `meta.total` (the route sends no
  `totalPages`), rejects a body that is not a JSON object or carries no
  usable total with `ValidationError`, and is documented to stop at the
  first 10,000 records.
- JSON:API envelope keys win: an attribute named `id`, `type`, `links`, or
  `relationships` no longer overwrites the envelope value while the
  envelope is flattened.
- `links` accepts nested link objects (`{"self": {"href": ...}}`) on
  resources and relationships.
- Integer resource ids still stringify; booleans and `null` ids now fail
  validation instead of becoming `"True"` / `"None"`.

### Fixed

- `DoiFilters.resource_type`, `DoiFilters.sample_group`, and
  `ProviderFilters.focus_area` serialize to their hyphenated upstream
  parameter names (`resource-type`, `sample-group`, `focus-area`).
- `GraphqlClient` no longer crashes when DataCite reports its GraphQL
  `errors` as plain strings.

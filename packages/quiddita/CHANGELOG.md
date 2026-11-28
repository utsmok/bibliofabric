# Changelog

All notable changes to quiddita are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Initial client for Wikidata's read interfaces:
  `QuidditaClient` with the `entities` (`get`, `batch_get`,
  `iterate_ids`), `search` (`search`, `iterate`, `collect`, `first`,
  `search_items`, `search_properties`), `claims`, `sitelinks`, `items`,
  `properties`, and `statements` resources.
- `QuidditaQueryClient` for the SPARQL query service on
  `query.wikidata.org`, exposed through `client.sparql` (`query`,
  `query_post`, `query_text`); it shares the settings object and the rate
  limiter with the main client.
- Generated sync twin: `QuidditaSyncClient` and the sync resource twins.
- Pydantic models for Action API entities, claims, snaks, REST items,
  properties, statements, search hits, and SPARQL 1.1 JSON results.
- `normalize_wikidata_id()` for id and URL normalization.
- `client.entity_data` for `Special:EntityData`: `get()` parses the `json`
  format into `Entity` and returns the RDF formats as typed text documents;
  `revision=` serves old revisions; `negotiate()` follows the
  `/entity/{id}` content-negotiation redirect.
- `client.search.suggest_items()` and `suggest_properties()` for the REST
  suggest routes.
- `client.lexemes` for the WikibaseLexeme REST lexeme route (lemmas, forms,
  senses).
- `client.utilities` for the Action read modules `wbavailablebadges`,
  `wbformatentities`, `wbformatvalue`, `wbparsevalue`, `wbsgetsuggestions`,
  and `wbcheckconstraints`.

### Changed

- `EntitiesClient` marks the inherited search entry points as unsupported:
  `search()`, `iterate()`, `collect()`, `first()`, and `count()` now raise
  `ConfigurationError` naming the class and method, before any HTTP call,
  because `wbgetentities` has no search route. `get()` and `batch_get()`
  are unchanged.
- `EntitiesClient.exists()` fetches the entity through `get()` and returns
  `False` on `NotFoundError`, instead of sending a HEAD request that no
  Wikidata route answers.
- `SearchClient.get()` and `SearchClient.exists()` raise
  `ConfigurationError` and `batch_get()` is disabled (`batch_size = 0`),
  because `wbsearchentities` has no per-id route. `iterate()`,
  `collect()`, and `first()` keep working and page by `continue`.
- Action API error bodies with HTTP 200 now raise bibliofabric errors:
  `no-such-entity` raises `NotFoundError`, `ratelimited` raises
  `RateLimitError`, and every other error code raises `APIError`. The
  request and response are attached where a client call provides them.
  Previously every such body raised `ConfigurationError`.
- `format_entities()`, `check_constraints()`, and the `properties` list of
  `suggestions()` are chunked at the 50 ids the upstream modules accept,
  and the chunk answers are merged into one result.
- `StatementsClient.for_entity()` accepts item and property ids only;
  lexeme and media ids raise `ConfigurationError` because the REST
  statements routes do not serve them. `get()` rejects statement ids
  without a `$` the same way.
- `lexemes.py` rejects non-`L` ids with `ConfigurationError` instead of
  `ValueError`.
- Redirected entities are kept instead of dropped. `batch_get()` keys a
  redirected entity under the requested id and reports the target id in
  `entity.id`; `iterate_ids()` yields it; `entity_data.get()` resolves it
  through the payload's `redirects` member and reports the requested id in
  `result.id`.
- `entity_data.negotiate()` sends the content-negotiation request to the
  configured `base_url` host instead of a hard-coded `www.wikidata.org`.
- `join_values()` accepts scalar `int`, `bool`, and `float` values instead
  of raising `TypeError`.
- `QuidditaClient.aclose()` closes the SPARQL subclient even when closing
  the main HTTP client fails.
- `EntitiesClient.iterate_ids()` validates `on_error` before sending any
  request, like the framework's `iterate()` does.
- `SparqlBindingValue.xml_lang` accepts the wire name `xml:lang`.
  `SparqlResult.results` is optional and a new `boolean` field accepts
  `ASK` answers; validation requires exactly one of the two.
- `Reference.snaks_order`, `Claim.qualifiers_order`, and
  `RestProperty.datatype` accept the dashed wire names `snaks-order`,
  `qualifiers-order`, and `data_type`.
- `RestSearchResult.display_label` is typed as `RestTerm | None` because
  the wire value is a `{language, value}` object, not a string.
- `get_settings` is exported from the package root.

### Fixed

- `normalize_wikidata_id()` rejects bare digit ids such as `"42"` (the
  prefix letter is required) and rejects lowercase `m` ids by uppercasing
  before the prefix check.
- The `DataValue` docstring now points to
  `quiddita.client.utilities.parse_value()` instead of the nonexistent
  `parse_time()`.

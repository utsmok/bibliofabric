# bibliofabric.orcid package notes

## Layout

`src/bibliofabric.orcid/_async/` is the single source of truth. `scripts/unasync.py`
generates `src/bibliofabric.orcid/_sync/`; never hand-edit it. The root
`conftest.py` generates the `tests/_sync/` copies of the tests before every
pytest run, and they are not committed.
Pure modules (config, dialect, models, unwrapper) live at the package root.

Resource clients live in `_async/resources.py`. All routes are bound to an
ORCID iD, so every view overrides `item_path()` to produce
`/{orcid}/{suffix}` and `normalize_id()` to accept URLs and compact ids via
`bibliofabric.ids.normalize_orcid`. `ORCID_ITEM_DIALECT` disables paging for
record-bound routes; `ORCID_SEARCH_DIALECT` maps `rows` to page size and
`start` to a zero-based offset.

The public surface is `OrcidClient.records` (`RecordsResource`), a plain
class that composes three private `Resource` views and delegates with
explicit typed signatures: `_RecordView` (get/exists/representation on
`/{orcid}/record`), `_SolrSearchView` (`/search/`, typed `SolrResult`),
and `_ExpandedSearchView` (`/expanded-search/`, typed `ExpandedResult`,
plus `csv()` which raises `ConfigurationError` for `page_size > 100`).
Every search entry point requires a non-blank query through
`_require_query`. `client.person` and `client.activities` are ordinary
`Resource` subclasses.

The client constructor takes keyword shortcuts `access_token=`,
`client_id=`, `client_secret=`, and `mailto=`; an explicit value overrides
the settings entry through `settings.model_copy(update=...)` before auth
resolution, and a held token still wins over a credential pair.

Single-item routes return typed models: `activities.work()`/`funding()`/
`peer_review()` via `_fetch_required` (a null body raises
`ValidationError`), `education()`/`employment()`/`affiliation_item()` via
`_fetch_item` into `Education`/`Employment`/`AffiliationItem`, and
`person.item()` into the model selected by `kind`. The inherited search
operations on record-bound views are disabled with
`unsupported_operation(..., use="records.get()")` so the
`ConfigurationError` names the call that works; the search views disable
`get()` and `exists()` pointing at `records.search()` /
`records.expanded_search()`. `batch_get` is disabled through
`batch_size = 0`.

## Upstream facts (verified 2026-11-27, about 48 paced requests)

- The models keep the API's own field names and wrappers. `Title.text` is
  the one convenience property: it reads `title.title.text` (a work's main
  title) so callers do not repeat the wrapper name.
- The record, person, and activities routes answer JSON with
  `Accept: application/json` (also with `application/vnd.orcid+json`) and
  XML with `application/xml` or no `Accept` header. `application/ld+json`
  answers 406 on the public API.
- `/{orcid}/biography` and `/{orcid}/emails` answer 404 (error code 9041)
  when the record has none. Empty lists such as keywords and peer-reviews
  answer 200 with an empty list. An unused section such as distinctions
  answered 404 in one run and 200 with an empty group in another; the
  section readers therefore turn any 404 into `None`.
- Single-item routes use the singular segment (`/{orcid}/work/1234`); the
  plural segment (`/{orcid}/works/1234`) answers the same body.
- The peer-reviews section nests three levels,
  `group[].peer-review-group[].peer-review-summary[]`: each `group` entry
  holds a duplicate cluster list, and each cluster holds the summaries
  ORCID considers the same review. Research resources use
  `group[].research-resource-summary[]`. Both shapes follow
  `activities-3.0.xsd` in the `ORCID/orcid-model` repository (checked
  2026-11-28), which is the schema reference when a fixture has no live
  data for a section.
- `/expanded-search/` answers `{"expanded-result": [...], "num-found": N}`;
  `start` past the total answers `{"expanded-result": null, "num-found": N}`.
  `rows=1000` and an unknown field such as `bogus-field:x` answer HTTP 500
  with a Solr exception in `developer-message`.
- `/search/` answers `{"result": [{"orcid-identifier": ...}], "num-found": N}`.
- ORCID documents 12 requests per second for anonymous and public API
  callers and 24 for the member API, with a burst of 40 and a 503 above the
  burst. Daily quotas are 25,000 reads per IP anonymously and 100,000 per
  client id for the public API. The client defaults to 4 requests per second.
- The credentials in the repo `.env` are public API credentials: the member
  API answers 403 on `https://api.orcid.org/v3.0/{orcid}/record`, so it is
  not wrapped. `ORCID_CLIENT_ID` and `ORCID_CLIENT_SECRET` mint a
  `/read-public` token through `ClientCredentialsAuth` (form-post client
  authentication); `ORCID_ACCESS_TOKEN` takes precedence. Test settings
  pass `access_token=None, client_id=None, client_secret=None`.
- The public data file is documented at
  `https://info.orcid.org/documentation/integration-guide/working-with-bulk-data`
  and hosted on `orcid.figshare.com`; the 2025 file is a 17.4 GB tar.gz of
  XML. The client does not cover it.

## Testing

Offline tests run without `PYTHONPATH` extras beyond the standard command in
the root AGENTS.md. To verify behavior against the real API, run the example
scripts in `packages/bibliofabric/examples/orcid/`; the client itself
throttles to the settings rate, so live runs stay paced.

Offline tests build `OrcidSettings(_env_file=None, ...)` with every
credential explicit. `access_token` and `client_secret` are `SecretStr`
fields: pass plain strings to the constructor, and read them with
`get_secret_value()`. Shared settings behavior is tested in
`packages/bibliofabric/tests/test_settings_matrix.py`, which clears every
`ORCID_` environment variable so the suite is independent of the shell and
`.env`.

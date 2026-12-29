# bibliofabric.osfpreprints: Project Guide

The OSF Preprints client (`bibliofabric.osfpreprints`) is an async +
generated-sync Python client for the OSF API v2 preprint routes and the
project (node) routes (https://api.osf.io/v2/).

## Architecture

Async I/O modules under `_async/` are the single source of truth;
`scripts/unasync.py` generates the `_sync/` twins
(`OsfPreprintsSyncClient`, `PreprintsSyncResource`, `ProjectsSyncResource`,
`ProvidersSyncResource`):

```
OsfPreprintsClient / OsfPreprintsSyncClient   # _async/client.py -> _sync/client.py
 ├─ projects                                  # _async/projects.py -> _sync/projects.py
 ├─ preprints                                 # _async/preprints.py -> _sync/preprints.py
 └─ providers                                 # _async/providers.py -> _sync/providers.py
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `OsfPreprintsClient(BaseApiClient)` with `OsfUnwrapper()`, `Accept: application/vnd.api+json`, `StaticTokenAuth` when `api_key` is set (OSF personal token, `Authorization: Bearer`), and cached resource properties. Public reads need no credentials. |
| `config.py` | `OsfPreprintsSettings`, env prefix `OSFPREPRINTS_`, `api_key` field, defaults 1 request per second and concurrency 2 (the OSF API publishes no rate-limit contract). |
| `dialect.py` | `OSF_DIALECT` (`page`, `page[size]`, default 10, cap 100, `sort`), `PROVIDERS_DIALECT` (default and cap 1000 for the provider list route), `PREPRINT_SORT_OPTIONS` (the six verified values). |
| `unwrapper.py` | `OsfUnwrapper` subclasses `JsonApiUnwrapper` and reads the pagination total from `links.meta.total`, where OSF serves it instead of `meta.total`. |
| `filters.py` | `PreprintFilters` (title, description, is_published, provider, reviews_state, tags, subjects, and four date fields each with `[gte]`/`[gt]`/`[lte]`/`[lt]` sub-key aliases) and `ProviderFilters` (`filter[name]`, exact match). Aliases are full bracketed query-parameter names. |
| `models/common.py` | `OsfResource` flattens the JSON:API envelope (envelope keys win), `OsfRelationship`/`OsfLinkedId`, `relationship_ids()`. |
| `models/preprint.py` | `OsfPreprint` (helpers `provider_id`, `primary_file_id`, `node_id`, `html_url`), `OsfCitation` (keeps the clashing `type` attribute as `citation_type`), `OsfStyledCitation`, `OsfContributor` (`user_id`), `OsfIdentifier`, `OsfInstitution`, `OsfLicenseRecord`, `OsfSubjectRef`, `OsfReviewAction`. |
| `models/provider.py` | `OsfPreprintProvider`, `OsfLicense`, `OsfCitationStyle`, `OsfSubject` (`parent_id`), `OsfTaxonomy`, `OsfModerator`, `OsfSubscription`, `OsfWithdrawRequest`, `OsfFooterLink`, `OsfTaxonomyRef`. |
| `models/file.py` | `OsfFile` validates both file shapes: the root folders of `/preprints/{id}/files/` and the full records of `/preprints/{id}/files/osfstorage/` (and of `/nodes/{id}/files/osfstorage/`). |
| `models/project.py` | `Project` is one API node (a project or a component): the node attributes plus `parent_id`, `root_id`, `html_url`. |
| `ids.py` | `osf_guid(value)` reads the five-character GUID out of a bare id, an `osf.io` or `osfdoi.org` URL, and a DOI under the four OSF registrants (`OSF_DOI_PREFIXES`); anything else raises `ConfigurationError`. |
| `_async/resources.py` | `OsfResourceBase` keeps trailing slashes on item paths (the slash-less path answers a 301) and rejects sorts outside `_sort_options` (OSF silently ignores unknown sorts). |
| `_async/preprints.py` | `PreprintsResource` with the sub-resource methods; each walks its route to a full list with private per-model scoped classes (`_PreprintFiles`, `_PreprintContributors`, and so on; the per-model classes keep the list-adapter cache correct). `citation()` and `styled_citation()` read a single record and validate it with `validate_model`. |
| `_async/providers.py` | `ProvidersResource` with per-provider sub-resources; `preprints(id, filters)` returns a `Page[OsfPreprint]` from `_ProviderPreprints`. |
| `_async/projects.py` | `ProjectsResource` (not a `Resource`: the node list route is not wrapped). `get(guid)` reads `/nodes/{id}/` and, on 404, reads the `Location` of the 302 that `/guids/{id}/` answers to name the referent (a node is returned, anything else raises `NotFoundError`). `files(guid, max_depth=4, max_nodes=200)` walks the osfstorage of the node and of its child nodes (BFS over `/nodes/{id}/children/`, depth-first through folders at `/nodes/{id}/files/osfstorage/{folder}/`) with `_NodeChildren` and `_NodeFiles`; every storage-root and folder listing counts against `max_nodes`. |

## Conventions

- Base URL `https://api.osf.io/v2/`. Numbered paging only (`page`,
  `page[size]`); there is no cursor mode, so `Page.next_cursor` stays
  `None` and `iterate()` walks pages.
- The documented provider route is `/providers/preprints/`; the legacy
  alias `/preprint_providers/` serves eight extra attributes on the detail
  route, which the model carries as optional fields.
- Token-backed routes (`review_actions`, `moderators`, `subscriptions`,
  `withdraw_requests`) answered 401 during development: models carry no
  attributes, shapes are unverified, and the docs say so.
- `/guids/{id}/` is a redirect (302, empty body), not a JSON:API document;
  read its `Location` with `follow_redirects=False`.
- No free-text search exists upstream (`q` is silently ignored); narrowing
  happens with filters. Unknown filter names answer 400 upstream, so the
  filter models carry only verified fields.

## Development

Commands live at the workspace root (see the root `AGENTS.md`). Package-specific bits:
regenerate twins with `uv run python scripts/unasync.py` and run the offline suite
with `uv run pytest packages/bibliofabric/tests/osfpreprints`. To verify behavior
against the real API, run the example scripts in
`packages/bibliofabric/examples/osfpreprints/`.

## Testing

`tests/osfpreprints/_async/` is the source of truth; the root `conftest.py`
generates the `tests/osfpreprints/_sync/` twins before every pytest run, and
they are not committed (plus hand-written `tests/osfpreprints/test_sync_in_event_loop.py`
and `tests/osfpreprints/test_dialect.py`).
pytest-httpx carries the responses; request-shape tests assert the bracketed
parameter names (`page[size]`, `filter[title]`, `filter[date_created][gte]`)
and the trailing-slash item paths. Fixtures under `tests/osfpreprints/fixtures/`
are trimmed real payloads; `identifier.json`, `institution.json`, and
`review_action.json` are spec-shaped because the live collections were empty
or 401-gated. Settings in tests are built with `_env_file=None, api_key=None`
so the suite passes with and without exported credentials.

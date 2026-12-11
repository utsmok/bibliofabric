# bibliofabric.signposting: Project Guide

The signposting client (`bibliofabric.signposting`) is an async +
generated-sync Python resolver for FAIR signposting: the typed links a
scholarly landing page serves in its HTTP `Link` header, following
signposting.org.

## Architecture

Unlike the resource-based clients, this package is one flat client: the
resolver has two user methods and no paging, so `SignpostingClient` carries
every method itself. Async I/O modules under `_async/` are the single
source of truth; `scripts/unasync.py` generates the `_sync/` twins:

```
SignpostingClient / SignpostingSyncClient   # _async/client.py -> _sync/client.py
```

| File(s) | Role |
|---|---|
| `_async/client.py` | `SignpostingClient(BaseApiClient)`. No credentials, no `default_headers` override. `resolve(url)` chases redirects from a landing page URL; `resolve_doi(doi)` first resolves through `https://doi.org`. The chase sends `HEAD` hop by hop (`follow_redirects=False`, so the core redirect handling does not hide the hop answers), switches to `GET` on a 303, retries a 405 with `GET` through the response carried on the raised `APIError`, and parses only the header of the answer that ends the chase. A `linkset` link is fetched with an `Accept` header that offers both RFC 9264 serializations and decoded by the answered media type. |
| `dialect.py` | `DOI_BASE_URL` (`https://doi.org`, the only fixed host; the client has no base URL of its own and every landing page URL arrives with the call), `LINKSET_JSON`, `LINKSET_TEXT`, `JSON_LINKSET_MEDIA_TYPES` (Dataverse answers `application/json` for a link set), `MAX_REDIRECTS` (10), `normalize_doi()` and `doi_path()` (imported from `bibliofabric.doi.dialect`, so both clients follow one DOI rule), `landing_url()` (validates an absolute http(s) URL and points DOI strings at `resolve_doi`). |
| `linkparse.py` | `parse_links(value, base_url)` (every RFC 8288 entry in order, with `type`/`profile`/`anchor` and one link per `rel` token; the core `parse_link_header` keeps only the first URL per token, which signposting cannot rely on), `link_urls(value)` (the core helper's plain mapping, exposed as `SignpostingResult.link_urls`), `linkset_from_links(links, document_url)` (groups an `application/linkset` body by `anchor`; entries without an anchor belong to the document URL). |
| `config.py` | `SignpostingSettings` (prefix `SIGNPOSTING_`): timeout 60 s, 2 req/s, concurrency 2, `follow_redirects` off. |
| `models.py` | `SignpostingLink` (`href`, `rel`, `media_type` alias `type`, `profile`, `anchor`; `extra="allow"` keeps `title`, `datetime`, and other attributes), `SignpostingResult` (`url` of the answer that ended the chase, `status`, `links`, `link_urls`, `linkset`), `SignpostingLinkset` (`groups`, alias `linkset`), `SignpostingLinksetGroup` (a before-validator turns the wire relation members into `links`, tolerating Dataverse's single-object `license` and dropping targets without `href`). `_LinksView` carries the relation properties (`cite_as`, `authors`, `describedby`, `describes`, `licenses`, `items`, `collections`, `types`, `linkset_links`) shared by the result and a link set group. |

## Conventions

- Base URL `https://doi.org` for `resolve_doi` only; `resolve()` sends
  absolute URLs as given and rejects anything else with
  `ConfigurationError`.
- Only the `Link` header is read. HTML `<link>` signposting (for example on
  Springer pages) is out of scope and yields an empty result.
- Link set failures raise; a result never carries a half-parsed link set.
- No sessions, no loguru: stdlib logging throughout.

## Development

Commands live at the workspace root (see the root `AGENTS.md`).
Package-specific bits: regenerate sync twins with
`uv run python scripts/unasync.py`, run the suite with
`uv run pytest packages/bibliofabric/tests/signposting`. To check behavior
against real servers, run the example scripts in
`packages/bibliofabric/examples/signposting/`.

## Testing

`tests/signposting/test_parse.py` and `test_dialect.py` are pure and use
fixtures captured from Zenodo and Dataverse
(`tests/signposting/fixtures/`). `tests/signposting/_async/` holds the
mocked client flows; the root `conftest.py` generates the `_sync` twins
before every pytest run, and they are not committed. Tests build settings
explicitly (`SignpostingSettings(_env_file=None, ...)`) and register
responses with `httpx_mock.add_response` in request order.

## Known gaps

- `author` links are implemented and tested from the signposting.org
  example header; no live server in the sweep served them.
- The `application/linkset` text serialization is verified against the
  RFC 9264 examples, not against a live server.
- HTTP 405 fallback is covered by mocked tests; no live server answered
  405 during the sweep.
- Harvard Dataverse answers its WAF challenge (HTTP 202, no links); the
  resolver returns an empty result instead of bypassing the challenge.

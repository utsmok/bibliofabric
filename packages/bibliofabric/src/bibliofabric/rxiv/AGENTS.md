# bibliofabric.rxiv: Project Guide

bibliofabric.rxiv is an async + generated-sync Python client for the bioRxiv and medRxiv API (`https://api.biorxiv.org`).

## Architecture

| Path | Contents |
|---|---|
| `_async/client.py` | `RxivClient(BaseApiClient)`: the four resources, and a keyword-only `mailto=` shortcut that feeds the `User-Agent` and wins over the `mailto` of `settings` |
| `_async/routes.py` | `DetailsResource`, `PublishedResource`, `FundersResource`, `StatisticsResource` on a shared private `_RoutesResource` base with request, page, and iterate helpers; the three paging resources also have `collect()` (bounded list), `first()`, and `count()`. Errors carry `request` and `response`; DOIs are percent-escaped in paths; empty ids, a negative cursor or limit, and an empty category raise `ConfigurationError` before a request; `recent()` wraps the cursorless N and Nd forms into one page. `details.by_doi()` and `published.by_doi()` also accept a `doi.org` URL and the bioRxiv/medRxiv content page URL: the client strips the version suffix and page decorations (the API answers a version-suffixed DOI with `DOI not recognizable`), and a content URL names its server, so `server` may stay `None`. Both go through `_RoutesResource._by_doi_on_servers`: without a named server they ask bioRxiv and then medRxiv, because the wrong server answers an empty collection. `details.download_jats()` takes a `Preprint` (fetches its `jatsxml` URL and returns the JATS XML as text) or a DOI in the `by_doi()` forms plus `server=` and `version=`, resolving the DOI through the `details` route first; a record with no usable `jatsxml` URL raises `ConfigurationError`, an unknown DOI or version raises `NotFoundError`. |
| `unwrapper.py` | `RxivUnwrapper` (`collection` or the `... content statistics` key, `messages[0]` totals and cursor) and `check_status()` |
| `models.py` | `Preprint`, `FunderDeclaration`, `PublishedArticle`, `ContentStatistic`, `UsageStatistic` (`extra="allow"`). The statistics models map blank, `NA`, and `n/a` markers on the count and year fields to `None` before validation. |
| `dialect.py` | Base URL, servers, page sizes, `date_range()` (accepts `date` and `datetime` and rejects dates that do not exist), `server_segment()` |
| `config.py` | `RxivSettings` (`RXIV_` prefix), 1 request per second, concurrency 1 |

The routes page by an offset in the path, not by a query parameter, so the clients do not subclass `Resource`.

## Upstream facts

- The API answers HTTP 200 for errors and puts the reason in `messages[0].status`, for example `Both dates must be in yyyy-mm-dd format` or `funder value not found`. Empty answers say `no posts found` or `no articles found for ...`. `check_status()` raises `APIError` (with the request and response attached) for the first kind and passes the second; the pass condition is a `no ` prefix that also contains `found`, or a status containing `not recognizable` (a DOI with no record).
- The "N most recent" (`/details/biorxiv/45`) and "last N days" (`/details/biorxiv/2d`) forms take no cursor: with one the API answers the date-format error. `recent()` sends them without a cursor; the N form answers one page (up to 30 details records), and the days form can answer hundreds of records at once. The `pub` route has the same forms (`/pub/25`, `/pub/7d`) for published articles; `PublishedResource.recent()` wraps them.
- DOIs travel in the path unescaped upstream; a DOI with parentheses, such as `10.1371/journal.pone(1)`, breaks the route, so the clients percent-escape the DOI segment with `quote(..., safe="/")`.
- bioRxiv and medRxiv share the `10.1101` prefix, and the wrong server answers HTTP 200 with an empty `collection`: `no posts found` on `details` (`/details/biorxiv/10.1101/2020.09.09.20191205` is a medRxiv preprint; fixture `details_doi_wrong_server_empty.json`) and `no articles found for published version of <doi>` on `pubs` (`pubs/biorxiv/` answers nothing for that DOI and `pubs/medrxiv/` one record, checked 2026-12-28). Without a named server `details.by_doi()` and `published.by_doi()` ask bioRxiv, then medRxiv, and raise `NotFoundError` when both are empty; a `server=` argument or a content URL names one server and only that one is asked.
- The funder route accepts date ranges only (from 2025-04-10 on); `30d` answers the date-format error.
- `messages[0].total` and `count_new_papers` are strings on some routes and numbers on others. `cursor` is a number on the first page and a string on later pages; the unwrapper reads both. A missing `total` means iteration continues and stops on the first empty page; a non-advancing `cursor` or `count` ends iteration.
- `authors` is one string with `;` between names; `published` is a DOI or `NA` (also `n/a` and the empty string); `version_number` is an int parsed from the id; `Preprint.date` and the `PublishedArticle` dates are `datetime.date`, and some records send them unpadded (`2026-8-17`), which the models pad before parsing. The statistics routes send blank or `NA` markers where a month has no data.
- The statistics routes put their records under `bioRxiv content statistics` or `medRxiv content statistics`, and `messages` is an object there, not a list.
- `Preprint.jatsxml` holds an absolute URL on the content host (`https://www.{server}.org/content/early/YYYY/M/D/<doi-suffix>.source.xml`), not a path on `api.biorxiv.org`; the date segment is the early-publication date, so the URL is not constructible from the DOI and version. The content host redirects its `content/early` paths (medRxiv to `content/medrxiv/early/...`), so `download_jats()` follows redirects, and it answers Cloudflare 429/503 pages under load.

## Testing

- Offline tests use trimmed real answers in `tests/fixtures` and pytest-httpx.

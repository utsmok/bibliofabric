---
title: "OpenAIRE upstream quirks"
---

# Upstream quirks

Behavior of the OpenAIRE and Scholexplorer services that the client works
around or documents.

## V4 page_size, offset, and OR-list caps

- `page_size` must be between `1` and `100` (in both offset and cursor modes);
  larger values return HTTP 400.
- Offset-based paging is limited to `offset <= 10,000` (`max_offset=10_000`);
  use cursor paging (`iterate()` or `cursor="*"`) for larger datasets.
- A single V4 filter field accepts at most 50 pipe-separated OR values
  (OpenAIRE Graph 1.6.0+); larger lists return HTTP 400.

OpenAire enforces all three caps client-side (`GRAPH_DIALECT.max_page_size = 100`,
`GRAPH_DIALECT.max_offset = 10_000`, and 50-value OR check raising `ConfigurationError`).

## Scholix V3 `linkProvider` and date-filter limitations

- `/v3/Links` does not declare `linkProvider` and silently ignores it; `/v2/Links`
  filters by `linkProvider` properly. OpenAire routes queries carrying
  `link_provider` to `/v2/Links` automatically.
- `/v3/Links` accepts `from` and `to` but returns zero rows for every tested
  date value. `/v2/Links` has no `from`/`to` parameters at all and silently
  ignores them (returning unfiltered links). Passing `from_date` or `to_date`
  to Scholix search or iterate methods raises `ConfigurationError` immediately
  so that callers never receive silent zero-row or unfiltered results; filter results
  by `link_publication_date` client-side instead, or query Graph V4 research
  products with `from_publication_date` / `to_publication_date`.

## Scholexplorer matches PIDs literally

`/v3/Links` and `/v2/Links` compare `sourcePid` and `targetPid` values as
literal strings, so a DOI resolver URL (`https://doi.org/10.5281/...`) or a
`doi:` prefix matches nothing while the bare DOI matches. The client
normalizes DOI-shaped `source_pid` and `target_pid` values to the bare DOI
before the request; non-DOI pids (PMIDs, handles) pass through unchanged.

## Facet totals are uneven

The V4 facet aggregation reports counts per value together with a header
`numFound`, but the numbers come from different aggregation paths and are not
guaranteed to agree; per-value counts can also differ from what a plain search
for that value reports. Treat `facets()` output as a rough distribution, not
an exact breakdown.

## Graph links and Scholix routes silently truncate at 100

On `/v3/research-products/links` and Scholexplorer `/v2/Links` & `/v3/Links`,
a page size of 100 or more silently returns 10 results without an error. The
client caps page sizes for these routes at 99.

## Graph links pages are not pinned

The links route has no cursor or sort, so a page window only makes sense if
the upstream ordering is stable. If the ordering changes between requests,
relations can be skipped or duplicated. The iterator stops on an empty page
or at the reported total, which bounds the walk but cannot prevent shifts.

## V3 by-id routes need raw colons

The `/v3/{entity}/{id}` routes take `prefix::suffix` identifiers with the
colons unencoded; percent-encoding them returns 404. The client leaves
colons in place.

## Only some fields are facetable

The `facets` parameter of a V4 search rejects unknown or non-aggregatable
fields with HTTP 400 ("Field 'x' is not facetable"; since the 2026-12-09
rename, an old name answers "Unknown field in 'facets'"). The aggregatable
names are in the `<endpoint>?filter=help` answer under `facets`: for research
products `type` and `accessRight` answer while a dropped name (for example
`language.label`, removed in the December 2026 rename) answers 400. A
rejected field fails the whole request.

## The 2026-12-09 filter and sort rename

On 2026-12-09 the Graph V4 API renamed its filter, sort, and facet field
names and started answering HTTP 400 `Unknown filter field` for the old
snake_case names. Examples: on `/v4/projects` `funder_short_name` became
`funding.funder.shortname`; on `/v4/research-products`
`affiliations.organization_id` became `organizations.id`; sorts went
camelCase (`start_date` became `startDate`). The valid names are listed at
`<endpoint>?filter=help`, and
`packages/bibliofabric/examples/openaire/check_filters.py` compares the
client's filter and sort models with those lists. The bibliofabric filter
models carry the new names and derive their Python names from them.

## The mid-December 2026 `ids.*` rename

In mid-December 2026 the API renamed more research-product filter fields
(each verified against the live `?filter=help` list on 2026-12-15):
`ids.doi`, `ids.pmid`, `ids.pmcid`, `ids.arxiv`, and `ids.handle` became the
single `pids.value`; `originalIds` became `originalId`;
`bestAccessRight.label` became `accessRight` (plus a new `accessRightId`);
`language.label` became `language` (plus `languageId`); and
`organizations.pids.value` was dropped. On organizations and datasources
`pid` became `pids.value`. Every old name answers HTTP 400 `Unknown filter
field`; `filter=pid:<doi>` still matches on research products but is not in
the help list, so the client sends `pids.value`. The recorded lists behind
`tests/openaire/fixtures/filter_help_live.json` pin this state.

## The `funder` filter needs care on both entities

On research products, `filter=projects.funder:EC` answers HTTP 200 with zero
rows for a quantum search whose unfiltered hits number 2.1M, while
`filter=links.funding.funder.shortname:EC` matches (checked 2026-12-09): the
plausible funder filter silently empties the result set. On projects, plain
`funder` matches the full grant id form only; use
`funding_funder_shortname` (wire `funding.funder.shortname`) for the short
name of a funder such as the European Commission.

## The V4 datasources `type` and `jurisdiction` filters return zero rows

`filter=type:aggregator::pubsrepository::unknown`,
`filter=type:pubsrepository::journal`, and
`filter=jurisdiction.label:Governmental` all answer zero rows for queries
whose unfiltered hits carry exactly those values, while `filter=country:NL`
and plain queries work. Combine a query with `country` (or another filter you
have verified) instead of `type` or `jurisdiction.label`.

## Software links are often tool citations

ScholeXplorer pools links from Crossref, DataCite and the text mining of
about 14 million PDFs. A paper that cites a software package produces a
link to a software research product titled "<name> software on GitHub"
(or GitLab), which OpenAIRE mints for the cited package. On a biomedical
corpus these links made up the majority of software links, about 30
percent of recent papers had any dataset or software link, and an older
trial corpus had none (measured by the fetchpdf project in November
2026). Such a link is a tool citation, not the paper's own deposit. A
deposit relation arrives as `IsSupplementTo`, `IsSupplementedBy`,
`HasPart` or `IsPartOf`.

## Scholexplorer sends no rate-limit headers

There is no 429 feedback to pace against, so the Scholix client
self-throttles to one request per second.

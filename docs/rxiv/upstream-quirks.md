---
title: "bioRxiv and medRxiv upstream quirks"
---

# Upstream quirks

These are behaviors of the bioRxiv and medRxiv API that the client works around.

## Errors arrive with HTTP 200

The API answers HTTP 200 for rejected requests and puts the reason in
`messages[0].status`, for example `Both dates must be in yyyy-mm-dd format`
or `funder value not found`. `check_status()` raises `APIError` with the
request and response attached for those answers. Empty answers pass. The
statuses `no posts found`, `no articles found for ...`, and
`DOI <doi> not recognizable` mean that the answer has no records.

## The recent forms take no cursor

The newest-posts forms, `/details/{server}/{N}` and
`/details/{server}/{N}d`, answer in one page and reject a trailing cursor
with the date-format error. The same forms exist on the `pub` route,
`/pub/{N}` and `/pub/{N}d`, for published articles. `details.recent()` and
`published.recent()` wrap them into a `Page` with `next_cursor=None`. The
funder route accepts date ranges only; a `30d` interval answers the
date-format error there.

## Values arrive in mixed forms

- `cursor` is a number on the first page and a string on later pages.
- `total` is a string on some routes and a number on others, and the
  cursorless recent answers omit it. The unwrapper reads both forms, and
  iteration without a `total` stops on the first empty page.
- `authors` is one string with `;` between the names;
  `Preprint.author_list` splits it.
- `published` is the journal DOI, or `NA`, `n/a`, or the empty string when
  the preprint is unpublished; `Preprint.published_doi` maps all of those
  to `None`.
- The statistics routes send the month counts as strings and blank or `NA`
  markers where a month has no data; `ContentStatistic` and
  `UsageStatistic` map the markers to `None` and coerce the counts to int.
- Some `details` records carry dates without a padded month or day, for
  example `2026-8-17` (seen for the DOI `10.64898/2026.11.20.768059`). The
  date fields of `Preprint` and `PublishedArticle` pad the parts before
  parsing.
- On the statistics routes `messages` is an object, not a list, and the
  records sit under `bioRxiv content statistics` or
  `medRxiv content statistics` instead of `collection`.

## DOIs travel unescaped in the path

A DOI with parentheses, such as `10.1371/journal.pone(1)`, breaks the
upstream route, so the client percent-escapes the DOI segment of
`details.by_doi()` and `published.by_doi()` paths. Empty DOIs and ROR ids raise
`ConfigurationError` before a request.

## The details and pub routes reject version-suffixed DOIs

The content pages of bioRxiv and medRxiv carry the DOI with a version
suffix (`https://www.biorxiv.org/content/10.1101/339747v1`), but the
`details` and `pub` routes answer that DOI with `DOI not recognizable`.
`details.by_doi()` and `published.by_doi()` strip the
suffix and the page decorations (`.full`, `.full.pdf`, `.abstract`)
before they build the path, so a pasted content URL works. A content URL
also names its server, which `by_doi()` uses when `server` is not passed.

## The wrong server answers an empty collection

bioRxiv and medRxiv share the `10.1101` DOI prefix, so a bare DOI does not
say which server holds the preprint. Asked for a preprint of the other
server, the API answers HTTP 200 with an empty `collection` and a
`messages[0].status` of `no posts found` on the `details` route or
`no articles found for published version of <doi>` on the `pubs` route.
The request
`https://api.biorxiv.org/details/biorxiv/10.1101/2020.09.09.20191205`
answers that way because the preprint is on medRxiv, and the test fixture
`details_doi_wrong_server_empty.json` holds the answer. The `pubs` route
behaves the same way: `pubs/biorxiv/10.1101/2020.09.09.20191205` answers
nothing and `pubs/medrxiv/10.1101/2020.09.09.20191205` one record
(checked 2026-12-28). For this reason `details.by_doi()` and
`published.by_doi()` ask bioRxiv and then medRxiv when no server is named,
and raise `NotFoundError` only when both answer nothing. A `server`
argument or a content URL names one server, and then only that server is
asked.

## No published rate limit

The API publishes no rate limit. The client defaults to one request per
second over one connection, configurable through
`RXIV_MAX_REQUESTS_PER_SECOND`.

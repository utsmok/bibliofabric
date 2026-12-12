---
title: "PubTator 3 upstream quirks"
---

# Upstream quirks

Behavior of the live PubTator 3 API that shapes how the client works,
observed on the deployment at
`https://www.ncbi.nlm.nih.gov/research/pubtator3-api` in December 2026.
Where a quirk affects bibliofabric.pubtator, the behavior of the client is
noted.

## No key, 3 requests per second

The API takes no key. Upstream documents 3 requests per second as the
callers' duty and sends no rate-limit headers, so nothing marks the
threshold; a caller that exceeds it answers with slow responses rather
than a typed error. bibliofabric.pubtator paces itself to 3 requests per
second by default (`PUBTATOR_MAX_REQUESTS_PER_SECOND`). Bulk annotation
needs belong on the NCBI FTP dump (`ftp.ncbi.nlm.nih.gov/pub/lu/PubTator3/`).

## Trailing slashes are part of the route

`/search/` and `/entity/autocomplete/` redirect (HTTP 301) to their
trailing-slash forms when asked without one, and the client does not follow
redirects by default; `/relations/` answers HTTP 404 with a trailing slash
that `/relations` answers with data. bibliofabric.pubtator pins each path
with its slash as the API wants it: `search/`, `entity/autocomplete/`, and
`relations`.

## The search page size is fixed at 10

`/search/` ignores a `page_size` parameter and always answers 10 hits per
page, paged by the 1-based `page` parameter with no cursor.
bibliofabric.pubtator declares the fixed size in its dialect, so
`search(page_size=...)` raises `ConfigurationError` instead of sending a
parameter upstream would ignore.

## The export route takes PMIDs only

`/publications/export/` answers HTTP 400 ("pmids is a mandatory
parameter") for a request that carries `pmcids` without `pmids`, so PMCID
addresses are not usable on their own despite the API documentation
listing them. `full=true` is the PMC full-text switch: with it, a PMID
that has a PMC copy comes back with every section, its `id` field carries
the PMCID digits, and `_id` turns into the `pmid|pmcid` composite.

## One unknown PMID kills the whole export request

The export route answers HTTP 400 ("Could not retrieve publications") when
any PMID in the list has no annotations; it does not skip the unknown id
and export the rest. bibliofabric.pubtator converts that answer to
`NotFoundError` in `export.get()` and lets it surface from
`export.by_ids()`, so a caller harvesting batches notices the gap instead
of reading a partial answer as complete.

## The `concepts` filter is ignored upstream

`concepts=gene` on the export route answers documents that still carry
disease and species annotations, and `concepts=bogus` is accepted
silently. bibliofabric.pubtator does not send the parameter; filter the
parsed annotations by `infons.type` instead.

## The search `facets` only carries journals on text queries

The `facets` member of a search answer holds `facet_fields` with a
`journal` histogram for free-text queries. bibliofabric.pubtator returns
the facets raw on `Page.meta`, because the upstream set of facet fields
is not documented.

## Entity keys are `@TYPE_name` accessions, not display names

The relations route and entity-key searches expect the autocomplete
`_id` (for example `@GENE_CFTR`); a display name answers the unfiltered
relation set for a different entity or no results. Autocomplete answers
are the way to the keys, and nearby synonyms are different entities
(`@CHEMICAL_remdesivir` and `@CHEMICAL_GS_441524_triphosphate`).

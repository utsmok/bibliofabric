---
title: "OLS upstream quirks"
---

# Upstream quirks

Behavior of the live OLS4 API at `https://www.ebi.ac.uk/ols4` that shapes
how the client works, observed on the public deployment on 2026-12-15.
Where a quirk affects bibliofabric.ols, the behavior of the client is
noted.

## Term IRIs are percent-encoded twice

The term route runs behind a Tomcat instance that decodes the path once
before OLS4 sees it, so an IRI sent once-encoded arrives decoded and the
route answers 400. Sending the IRI double-encoded works: the client
encodes the IRI with `urllib.parse.quote` and encodes that result again
(`api/ontologies/efo/terms/http%253A%252F%252Fwww.ebi.ac.uk%252Fefo%252FEFO_1001503`).
httpx preserves the existing `%` escapes, so the wire request carries the
doubled form. Bare short forms (`EFO_1001503`) are not paths this route
accepts; the client raises `ConfigurationError` for them instead.

Observed requests:

```text
GET /api/ontologies/efo/terms/http%3A%2F%2Fwww.ebi.ac.uk%2Fefo%2FEFO_1001503  -> 400 (Tomcat error page)
GET /api/ontologies/efo/terms/http%253A%252F%252Fwww.ebi.ac.uk%252Fefo%252FEFO_1001503  -> 200
```

## Search and select answer a raw Solr envelope

`/api/search` and `/api/select` return the Solr response verbatim:
`responseHeader` (with `params` and `QTime`), `response` with `numFound`,
`start`, and `docs`, and `facet_counts` for search. There is no
OLS-specific wrapper. The client reads `response.docs` as the records and
`numFound` as `Page.total`; the rest of the envelope stays in `Page.meta`.
A body without the `response` object raises `APIError` instead of parsing
as zero hits.

## Select docs are lean

The autocomplete route trims its docs: they carry `iri`, `label`,
`ontology_name`, `ontology_prefix`, `obo_id`, `short_form`, `description`,
and `type`, but no `synonyms` key, while the search route and the term
route include synonyms. `OlsTerm.synonyms` is therefore an empty list for
select results; use `terms.get` or `search` when you need them.

## Route names disagree with the REST docs

The browsable docs at `https://www.ebi.ac.uk/ols4/help` advertise
`/api/select`, `/api/search`, and `/api/ontologies/{ontology}/terms`
relative to the `/ols4` base path. Term lookups also exist as
`/api/terms?iri=`; the client uses the per-ontology path form because it
is the form the UI itself uses and it needs no separate parameter
handling.

## Obsolete classes are not flagged in search

Retired classes keep their records: EFO still answers search hits for
obsolete terms such as `EFO_0000400` (marked obsolete in the ontology
itself), and the docs do not carry an `is_obsolete` flag the client could
filter on. Callers who must exclude retired terms should check the
definition or upstream ontology, not the search answer.

## Counts depend on the filters actually sent

The same query text answered `numFound: 10382` without an ontology filter
and `113` with `ontology=efo` minutes apart, so the count always reflects
the filters on the request, not the query text alone. A missing optional
parameter is not a wildcard across deployments either; assert on counts
only with the full parameter set fixed.

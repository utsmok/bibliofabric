---
title: "OpenCitations: Index API"
---

# Index API

The Index API v2 (`https://api.opencitations.net/index/v2`) stores who cites whom. `client.index` exposes one method per documented operation; every method sends one GET and returns the complete result. Later blocks on this page reuse the `client` created here.

```python
from bibliofabric.opencitations import OpenCitationsClient

client = OpenCitationsClient()

rows = await client.index.citations("doi:10.1108/jd-12-2013-0166")
row = rows[0]
print(row.oci)
print(row.creation, row.timespan, row.journal_sc, row.author_sc)
print(row.cited_identifiers[:2])
```

```text
06012708740-06180334099
2025-06-24 P10Y3M15D no no
[ParsedIdentifier(scheme='omid', value='br/06180334099'), ParsedIdentifier(scheme='doi', value='10.1108/jd-12-2013-0166')]
```

## Get citations and references

`citations(id)` returns the incoming citations of one entity. Every row records a reference in which the entity is cited. `references(id)` returns the outgoing references. Each `Citation` row carries `oci`, the space-separated `citing` and `cited` identifier strings (also parsed into `citing_identifiers` and `cited_identifiers`), the `creation` date (which may be partial, `2013-07`), the `timespan` duration (which may be negative), and the `"yes"`/`"no"` self-citation flags `journal_sc` and `author_sc`.

`id` is a prefixed identifier. The Index API accepts `doi:`, `omid:`, `pmid:`, `issn:`, and `isbn:`. A bare DOI or resolver URL (`10.1038/nature12373`, `https://doi.org/10.1038/nature12373`) and a hyphenated bare ISSN gain their prefix in the client; anything else, including `openalex:` ids, raises `ConfigurationError` before a request is sent.

An unknown identifier is not an error. The API answers 200 with `[]`, and the method returns an empty list. The client percent-encodes the identifier for the URL path, so a DOI that contains `#`, `?`, parentheses, or angle brackets arrives whole.

## Look up one citation by OCI

`citation(oci)` returns the single citation with this Open Citation Identifier, or `None`. The `oci:` prefix is optional:

```python
row = await client.index.citation("06101801781-06180334099")
print(row.oci, row.creation)
```

```text
06101801781-06180334099 2021-03-10
```

## Count citations and references

`citation_count(id)` and `reference_count(id)` return the number of incoming citations and outgoing references of one entity. `venue_citation_count(issn)` returns the incoming citations to all entities published in one venue; this operation accepts only `issn:` ids:

```python
incoming = await client.index.citation_count("doi:10.1108/jd-12-2013-0166")
outgoing = await client.index.reference_count("doi:10.1108/jd-12-2013-0166")
venue = await client.index.venue_citation_count("issn:0138-9130")
print(incoming, outgoing, venue)
```

```text
57 45 107750
```

The JSON body carries the count as a string (`{"count": "57"}`) even though the documentation types it as int; the `Count` model coerces it.

## Shape the rows

`citations()`, `references()`, and the Meta row operations accept four parameters that the server applies in this order:

1. `require`: drop rows whose field is empty. A string or a list of field names; the parameter repeats.
2. `filters`: keep rows matching a regular expression, or `=`, `<`, `>` with a value, as in `creation:>2019-12`. The parameter repeats.
3. `sort`: `asc(field)` or `desc(field)`, for example `desc(creation)`. The parentheses must match; anything else raises `ConfigurationError` before a request is sent.
4. `output_format`: `"json"` (default) or `"csv"`.

```python
rows = await client.index.citations(
    "doi:10.1108/jd-12-2013-0166",
    require="creation",
    filters="creation:>2019-12",
    sort="desc(creation)",
)
print(len(rows), rows[0].creation)
```

```text
15 2025-06-24
```

With `output_format="csv"` the server returns its CSV table; the client parses it into the same models, because the CSV header repeats the JSON field names:

```python
rows = await client.index.citations("doi:10.1108/jd-12-2013-0166", output_format="csv")
print(len(rows), type(rows[0]).__name__)
```

```text
57 Citation
```

The `output_format` parameter overrides the `Accept` header server-side, so the header alone never changes the representation.

## Query the SPARQL endpoint

Each OpenCitations dataset has a SPARQL endpoint on a second host: `https://sparql.opencitations.net/index` for the Index dataset and `https://sparql.opencitations.net/meta` for the Meta dataset. `sparql()` sends a SELECT or ASK query and returns the SPARQL 1.1 JSON answer as a `SparqlResult`; `rows()` flattens the bindings into plain strings:

```python
result = await client.index.sparql(
    "SELECT ?ci ?citing ?cited WHERE { "
    "?ci <http://purl.org/spar/cito/hasCitingEntity> ?citing ; "
    "<http://purl.org/spar/cito/hasCitedEntity> ?cited } LIMIT 3"
)
for row in result.rows():
    print(row["citing"], "cites", row["cited"])
```

```text
https://w3id.org/oc/meta/br/0601 cites https://w3id.org/oc/meta/br/061203747253
https://w3id.org/oc/meta/br/0601 cites https://w3id.org/oc/meta/br/061203747376
https://w3id.org/oc/meta/br/0601 cites https://w3id.org/oc/meta/br/061403272996
```

`SparqlResult` keeps the whole answer: `head.vars`, `results.bindings` as `SparqlBindingValue` entries, `boolean` for an ASK query, and `meta` with the query time and the row count the server reports.

`sparql_text()` returns the raw body of another representation: `output_format` is one of `json`, `xml`, `csv`, `tsv`, `turtle` (the default), or `n-triples`, sent through the `Accept` header. Use it for CONSTRUCT and DESCRIBE queries, because their answers are RDF documents; the endpoint answers Turtle even when a CONSTRUCT query asks for JSON:

```python
turtle = await client.index.sparql_text(
    "CONSTRUCT { ?ci <http://purl.org/spar/cito/hasCitingEntity> ?citing } "
    "WHERE { ?ci <http://purl.org/spar/cito/hasCitingEntity> ?citing } LIMIT 3"
)
print(turtle.splitlines()[0])
```

```text
<https://w3id.org/oc/index/ci/0601-061203747253> <http://purl.org/spar/cito/hasCitingEntity> <https://w3id.org/oc/meta/br/0601> .
```

Both methods send the query in the URL of a GET request by default. Pass `method="POST"` to send it in a form body instead, which suits long queries. The `timeout` argument sets a per-request timeout in seconds. An empty query or an unknown `output_format` raises `ConfigurationError` before a request is sent, and a malformed query answers 400, which raises `APIError`. Errors are covered in [errors](../guide/errors.md).

## Where to go next

- [Meta API](meta-api.md) for the bibliographic metadata of the cited entities.
- [Upstream quirks](upstream-quirks.md) for the identifier schemes the server really accepts.

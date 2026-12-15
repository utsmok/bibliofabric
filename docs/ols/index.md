---
title: "OLS"
---

# OLS

The OLS client (`bibliofabric.ols`) reads the
[EBI Ontology Lookup Service 4](https://www.ebi.ac.uk/ols4): ontology
terms from more than 200 life-science ontologies (EFO, HPO, MONDO, CHEBI,
and the rest of the OBO stack) with labels, definitions, synonyms, and
cross references. Calls return typed Pydantic models through an async
client and a generated sync twin.

The client covers what bibliofabric callers need from an ontology service:
find terms by text, complete a label while typing, and read one term with
its synonyms. Ontology-level routes (hierarchies, individuals, properties)
are not covered.

## Credentials

The API needs no credentials. The client paces itself to 5 requests per
second with 5 concurrent requests. Tune both with
`OLS_MAX_REQUESTS_PER_SECOND` and `OLS_MAX_CONCURRENCY`; see the
[settings guide](../guide/settings.md). The constructor also takes a
keyword-only `mailto=` contact address; it overrides `OLS_MAILTO` and
appears in the `User-Agent` the client sends.

## Quick start

```python
import asyncio

from bibliofabric.ols import OlsClient


async def main() -> None:
    async with OlsClient() as client:
        page = await client.search("diabetes mellitus", ontology="efo", rows=5)
        print(page.total)
        for term in page:
            print(term.obo_id, term.label)

        term = await client.terms.get("efo", "http://www.ebi.ac.uk/efo/EFO_1001503")
        print(term.label)
        print(term.synonyms[:3])


asyncio.run(main())
```

```text
113
MONDO:0005015 diabetes mellitus
EFO:0000400 diabetes mellitus
type II diabetes mellitus with acanthosis nigricans
Type 2 diabetes mellitus with acanthosis nigricans
...
```

`search` matches labels, synonyms, and definitions token by token;
`exact=True` restricts the match to whole labels. Pass `ontology=` to
search a single ontology, or omit it to search all of them. The answer is
a `Page`: `total` carries Solr's `numFound`, iterating yields `OlsTerm`
records, and `meta` keeps the rest of the Solr envelope
(`responseHeader`, `facet_counts`).

`select` is the autocomplete query behind the OLS4 search box. It prefers
prefix matches on labels and synonyms and answers a plain list:

```python
terms = await client.select("alzheimer", ontology="efo", rows=3)
print(terms[0].short_form, terms[0].label)
```

## Sync quick start

```python
from bibliofabric.ols import OlsSyncClient

with OlsSyncClient() as client:
    term = client.terms.get("efo", "http://www.ebi.ac.uk/efo/EFO_1001503")
    print(term.label, term.obo_id)
```

```text
type II diabetes mellitus with acanthosis nigricans EFO:1001503
```

Use the sync client in scripts, notebooks, or threads; it never starts or
touches an event loop. See
[async and sync clients](../guide/async-sync.md) for when each fits.
Both variants take the same parameters and raise the same errors.

## What the client offers

| Attribute | Returns | Methods |
|---|---|---|
| `search()` | `Page[OlsTerm]` | full-text term search (`q`, `ontology`, `exact`, `rows`) |
| `select()` | `list[OlsTerm]` | autocomplete queries (`q`, `ontology`, `rows`) |
| `terms` | `OlsTerm` | `get(ontology, iri)` for a single term with synonyms |

`terms.get` needs the full IRI (`http://www.ebi.ac.uk/efo/EFO_1001503`);
a bare short form raises `ConfigurationError` before a request is sent,
because the route answers 400 for it. The client percent-encodes the IRI
twice; see [upstream quirks](upstream-quirks.md).

## Models

`OlsTerm` carries the fields every route answers: `iri`, `label`,
`ontology_name`, `obo_id`, `short_form`, `description`, and `synonyms`.
Every field is optional, because lean route answers omit fields (select
docs carry no `synonyms` key). Fields the route answers that the model
does not declare stay reachable as extra attributes, for example
`ontology_prefix` and `type` on search and select docs. Unknown routes
raise the framework errors: `NotFoundError` for a missing term,
`APIError` for a body without the Solr envelope.

## Next

- [Upstream quirks](upstream-quirks.md): behavior of the live API that
  shapes the client.
- [API reference](reference.md): mkdocstrings pages.

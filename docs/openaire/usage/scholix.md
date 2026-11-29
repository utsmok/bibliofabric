# Scholix

`client.scholix` searches Scholexplorer, the OpenAIRE service for scholarly links. It talks to `api.scholexplorer.openaire.eu` through a second internal client that shares the Graph client's credentials and throttles itself to one request per second, because the host sends no rate-limit headers.

```python
from bibliofabric.openaire import OpenAireClient, ScholixFilters

client = OpenAireClient()
```

Later blocks reuse this `client`. In your own scripts, open it with
`async with OpenAireClient() as client:` so that the HTTP session closes.

```python
page = await client.scholix.search_links(
    ScholixFilters(sourcePid="10.1038/nature12373"), page_size=3
)
print(page.total, "links reported")
for link in page.results:
    source = link.source.title if link.source else "?"
    target = link.target.title if link.target else "?"
    kind = link.relationship_type.name if link.relationship_type else "?"
    print(" ", kind, "|", source, "->", target)
```

```text
32 links reported
  IsRelatedTo | Nanometre-scale thermometry in a living cell -> Characterization of Milled High-Pressure High-Temperature NV-Center Nanodiamonds for Single-Photon Source Applications
  IsRelatedTo | Nanometre-scale thermometry in a living cell -> The Critique of quantum mind: measurement, consciousness, delayed choice, and lost coherence
  IsRelatedTo | Nanometre-scale thermometry in a living cell -> Chemical Functionalization of Nanodiamonds: Opportunities and Challenges Ahead
```

The API requires one of `sourcePid`, `targetPid`, `sourcePublisher`, `targetPublisher`, `sourceType`, or `targetType`; a bare query returns HTTP 400. `iterate_links()` walks every matching link at 99 per page; page sizes of 100 or more silently return 10 results (see [upstream quirks](../quirks.md)).

## Versions

V3 is the default endpoint. Queries that carry `linkProvider` route to V2 automatically, because `/v3/Links` silently ignores `linkProvider` while `/v2/Links` filters by it:

```python
page = await client.scholix.search_links(
    ScholixFilters(sourcePid="10.1038/nature12373", linkProvider="Crossref"),
    page_size=3,
)
print(page.total, "links")
```

```text
26 links
```

`search_links_v2()` and `iterate_links_v2()` force the V2 endpoint directly.

Passing `from_date` or `to_date` raises `ConfigurationError` before a request goes out. V3 returns zero rows for date filters and V2 silently ignores date parameters. Filter results by `link_publication_date` client-side, or query Graph V4 research products with `from_publication_date` and `to_publication_date`.

## Providers and publishers

```python
providers = await client.scholix.list_link_providers()
print(len(providers), "providers; first:", providers[0].name)

publishers = await client.scholix.list_link_publishers(in_target=True, name="Elsevier")
print([p.name for p in publishers[:3]])
```

```text
72 providers; first: KU Leuven RDR
['Physical Review D', 'Circulation Research', 'Oncogene']
```

The provider and publisher helpers use the V2 routes. `get_kpi()` returns the Prometheus metrics document as plain text.

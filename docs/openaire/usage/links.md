# Links

The Graph links route (`/v3/research-products/links`) returns relations between research products. `LinksFilters` takes individual parameters, not the V4 filter expression, and the route requires at least one of the pid, publisher, or type parameters; a bare query returns HTTP 400. Reach it through `client.research_products` (`search_links`, `iterate_links`, `get_relations_info`). The exported `LinksResource` class serves list reads only: `get`, `exists`, and `batch_get` on it raise `ConfigurationError`, because relation records carry no id and the route has no by-id form.

```python
from bibliofabric.openaire import LinksFilters, OpenAireClient

client = OpenAireClient()
```

Later blocks reuse this `client`. In your own scripts, open it with
`async with OpenAireClient() as client:` so that the HTTP session closes.

```python
page = await client.research_products.search_links(
    LinksFilters(sourcePid="10.1038/nature12373"),
    page=0,
    page_size=3,
)
print(page.total, "relations reported")
for relation in page.results:
    if relation.source and relation.target and relation.relType:
        print(" ", relation.relType.name, "|", relation.target.title)
```

```text
32 relations reported
  cites | Two-photon Excited Fluorescence of Nitrogen-Vacancy Centers in Proton-Irradiated Type Ib Diamond
  cites | Quantum Dot Nano Thermometers Reveal Heterogeneous Local Thermogenesis in Living Cells
  cites | Nanoscale thermal probing
```

Pages are 0-indexed and page sizes cap at 99. A size of 100 or more silently returns 10 results (see [upstream quirks](../quirks.md)). Filter fields are `sourcePid`, `targetPid`, `sourcePublisher`, `targetPublisher`, `sourceType`, `targetType` (`publication`, `dataset`, `software`, `other`), `relation`, `fromDate`, and `toDate`.

`iterate_links()` walks every matching relation at 99 per page and stops on an empty page or at the reported total:

```python
fetched = 0
async for relation in client.research_products.iterate_links(
    LinksFilters(sourcePid="10.1038/nature12373"), limit=10
):
    fetched += 1
print(fetched)
```

```text
10
```

The route has no cursor and no sort, so page windows are not pinned: if upstream reorders between requests, pages can shift and relations can be skipped or duplicated. Keep the walk bounded with `limit`.

## Relation types

`get_relations_info()` returns the relation types the endpoint can produce, each with its inverse and description:

```python
info = await client.research_products.get_relations_info()
print(len(info), "relation types")
print(info[0].relation, "<->", info[0].inverse)
```

```text
19 relation types
Cites <-> IsCitedBy
```

For offline code, `bibliofabric.openaire` re-exports the same vocabulary as static data:

```python
from bibliofabric.openaire import relation_inverse

print(relation_inverse("Cites"))  # IsCitedBy
print(relation_inverse("IsRelatedTo"))  # IsRelatedTo (symmetric)
print(relation_inverse("nonsense"))  # None
```

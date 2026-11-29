---
title: "OpenAlex: Publishers"
---

# Publishers

`client.publishers` talks to the `/publishers` endpoint and returns `Publisher` models. Publisher hierarchies are trees. `lineage` lists the ancestors nearest first, and `hierarchy_level` selects top-level publishers (0) or their children. Later blocks reuse the `client` from the first block.

```python
from bibliofabric.openalex import OpenAlexClient

client = OpenAlexClient()
```

```python
publisher = await client.publishers.get("P4310319900")
print(publisher.id, "|", publisher.display_name)
```

```text
https://openalex.org/P4310319900 | Springer Science+Business Media
```

## Get a publisher by ROR id

`get()` accepts bare OpenAlex ids, full OpenAlex URLs, and ROR ids in bare (`02scfj030`), `ror:` prefixed, or `https://ror.org/` form. The ROR value of a record is on `publisher.ids.ror`.

```python
publisher = await client.publishers.get("https://ror.org/02scfj030")
print(publisher.id, "|", publisher.display_name)
```

```text
https://openalex.org/P4310320990 | Elsevier BV
```

## Search publishers

Useful `PublishersFilters` fields: `display_name`, `country_codes`, `continent`, `hierarchy_level`, `lineage`, `ror`, `works_count` (ints or range strings such as `">1000"`), and `display_name.search`.

```python
page = await client.publishers.search(
    {"hierarchy_level": 0},
    select=["id", "display_name"],
    page_size=2,
)
print(page.total)
for publisher in page.results:
    print(publisher.display_name)
```

```text
17078
Elsevier BV
Wiley
```

The other shared operations behave as on every resource; see [works](works.md).

---
title: "OpenAlex: Keywords"
---

# Keywords

`client.keywords` talks to the `/keywords` endpoint and returns `Keyword` models. Keyword ids are slugs (`photosynthesis`), not `K...` codes, and `get()` normalizes the id before the request; a bare slug and a full URL both resolve. Later blocks reuse the `client` from the first block.

```python
from bibliofabric.openalex import OpenAlexClient

client = OpenAlexClient()
```

```python
keyword = await client.keywords.get("photosynthesis")
print(keyword.id, "|", keyword.display_name)
```

```text
https://openalex.org/keywords/photosynthesis | photosynthesis
```

## Search keywords

`KeywordsFilters` has three fields: `display_name`, `works_count` (ints or range strings such as `">1000"`), and `display_name.search`.

```python
page = await client.keywords.search(
    {"display_name.search": "photosynthesis"},
    page_size=2,
)
print(page.total, [(k.id, k.display_name) for k in page.results])
```

```text
84 [('https://openalex.org/keywords/photosynthesis', 'photosynthesis'), ('https://openalex.org/keywords/artificial-photosynthesis', 'artificial photosynthesis')]
```

The other shared operations (`iterate`, `collect`, `first`, `count`, `batch_get`, `sample`, `group_by`, `iterate_group_by`) behave as on every resource; see [works](works.md).

---
title: "OpenAlex: Sources"
---

# Sources

`client.sources` talks to the `/sources` endpoint and returns `Source` models: journals, repositories, and conference proceedings. Later blocks reuse the `client` from the first block.

```python
from bibliofabric.openalex import OpenAlexClient

client = OpenAlexClient()
```

```python
source = await client.sources.get("S137773608")
print(source.id, "|", source.display_name)
```

```text
https://openalex.org/S137773608 | Nature
```

## Get a source by ISSN

`get()` accepts a hyphenated ISSN (`0028-0836`), an `issn:` prefixed value, or an ISSN-L; the client normalizes the value before the request. All identifiers of a source are on `source.ids` (`issn`, `issn_l`).

```python
source = await client.sources.get("0028-0836")
print(source.id, "|", source.display_name)
```

```text
https://openalex.org/S137773608 | Nature
```

## Search sources

Useful `SourcesFilters` fields: `display_name`, `type`, `is_oa`, `host_organization`, `issn`, `issn_l`, `has_apc`, `has_issn`, `is_global_south`, `continent`, `works_count` and `cited_by_count` (ints or range strings such as `">1000"`), `display_name.search`, and the summary-stat filters `summary_stats.2yr_mean_citedness`, `summary_stats.h_index`, and `summary_stats.i10_index`. Pass the publisher (`P...`) or institution (`I...`) id under `host_organization`.

```python
page = await client.sources.search(
    {"is_oa": True, "continent": "europe"},
    select=["id", "display_name"],
    page_size=2,
)
print(page.total)
for source in page.results:
    print(source.display_name)
```

```text
19301
Scientific Reports
Journal of Physics Conference Series
```

The other shared operations (`iterate`, `collect`, `first`, `count`, `batch_get`, `sample`, `group_by`, `iterate_group_by`) behave as on every resource; see [works](works.md) and [paging](../../guide/paging.md).

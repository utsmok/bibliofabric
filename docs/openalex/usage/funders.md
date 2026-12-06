---
title: "OpenAlex: Funders"
---

# Funders

`client.funders` talks to the `/funders` endpoint and returns `Funder` models. Later blocks reuse the `client` from the first block.

```python
from bibliofabric.openalex import OpenAlexClient

client = OpenAlexClient()
```

```python
funder = await client.funders.get("F4320306100")
print(funder.id, "|", funder.display_name)
```

```text
https://openalex.org/F4320306100 | National Endowment for the Humanities
```

## Get a funder by ROR id

`get()` accepts bare OpenAlex ids (`F...`), full OpenAlex URLs, and ROR ids in bare (`04jsz6e67`), `ror:` prefixed, or `https://ror.org/` form. The ROR value of a record is on `funder.ids.ror`.

```python
funder = await client.funders.get("https://ror.org/04jsz6e67")
print(funder.id, "|", funder.display_name)
```

```text
https://openalex.org/F4320321800 | Nederlandse Organisatie voor Wetenschappelijk Onderzoek
```

## Search funders

Useful `FundersFilters` fields: `display_name`, `country_code`, `continent`, `is_global_south`, `ror`, `works_count` (ints or range strings such as `">1000"`), `awards_count`, `display_name.search`, and the summary-stat filters `summary_stats.2yr_mean_citedness`, `summary_stats.h_index`, and `summary_stats.i10_index`.

```python
page = await client.funders.search(
    {"country_code": "nl"},
    select=["id", "display_name"],
    page_size=2,
)
print(page.total)
for funder in page.results:
    print(funder.display_name)
```

```text
539
Nederlandse Organisatie voor Wetenschappelijk Onderzoek
ZonMw
```

The grant-era names are gone upstream. The live API returns `awards_count` (not `grants_count`), while `works_api_url` still appears on live funder objects. For the grants themselves, use [awards](awards.md). The other shared operations behave as on every resource; see [works](works.md).

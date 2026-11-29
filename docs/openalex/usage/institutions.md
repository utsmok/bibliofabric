---
title: "OpenAlex: Institutions"
---

# Institutions

`client.institutions` talks to the `/institutions` endpoint and returns `Institution` models. Later blocks reuse the `client` from the first block.

```python
from bibliofabric.openalex import OpenAlexClient

client = OpenAlexClient()
```

```python
institution = await client.institutions.get("I193662353")
print(institution.id, "|", institution.display_name)
```

```text
https://openalex.org/I193662353 | Utrecht University
```

## Get an institution by ROR id

`get()` accepts bare OpenAlex ids, full OpenAlex URLs, and ROR ids in bare (`04pp8hn57`), `ror:` prefixed, or `https://ror.org/` form. The ROR value of a record is on `institution.ids.ror`.

```python
institution = await client.institutions.get("https://ror.org/04pp8hn57")
print(institution.id, "|", institution.display_name, "|", institution.country_code)
```

```text
https://openalex.org/I193662353 | Utrecht University | NL
```

## Search institutions

Useful `InstitutionsFilters` fields: `display_name`, `country_code`, `type`, `ror`, `continent`, `is_global_south`, `has_ror`, `is_super_system`, `works_count` and `cited_by_count` (ints or range strings such as `">1000"`), and `display_name.search`.

```python
page = await client.institutions.search(
    {"country_code": "nl"},
    query="utrecht",
    select=["id", "display_name"],
    page_size=2,
)
print(page.total, [(r.id, r.display_name) for r in page.results])
```

```text
2 [('https://openalex.org/I193662353', 'Utrecht University'), ('https://openalex.org/I3018483916', 'University Medical Center Utrecht')]
```

## Work with lineage and associated institutions

`institution.lineage` lists the institution and its ancestors, nearest first. Filter on it with `{"affiliations.institution.lineage": ror_or_id}` when you want every affiliate of a parent institution. `institution.associated_institutions` carries the related records, and its relationship values include `predecessor`, matching what the live API returns.

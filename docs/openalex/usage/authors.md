---
title: "OpenAlex: Authors"
---

# Authors

`client.authors` talks to the `/authors` endpoint and returns `Author` models. Later blocks reuse the `client` from the first block.

```python
from bibliofabric.openalex import OpenAlexClient

client = OpenAlexClient()
```

```python
author = await client.authors.get("A5089275346")
print(author.id, "|", author.display_name)
```

```text
https://openalex.org/A5089275346 | Antonio Luna G
```

## Get an author by ORCID

`get()` accepts bare OpenAlex ids, full OpenAlex URLs, and ORCID iDs in any common form (`0000-0002-1825-0097`, `orcid:0000-0002-1825-0097`, or the `https://orcid.org/` URL). The client normalizes the value before the request.

```python
author = await client.authors.get("0000-0002-1825-0097")
print(author.id, "|", author.display_name)
```

```text
https://openalex.org/A5107912964 | Aida Hayani
```

One ORCID can map to more than one OpenAlex author record when the upstream profiles were never merged; check `author.observed_orcids` for the other records that share the iD.

## Search authors

`search()` takes a filter model or dict, a free-text `query`, and the shared paging arguments. Useful `AuthorsFilters` fields: `orcid`, `display_name`, `works_count`, `cited_by_count`, `has_orcid`, `topics.id`, `affiliations.institution.id`, `last_known_institutions.id`, `last_known_institutions.country_code`, `last_known_institutions.lineage`, `last_known_institutions.ror`, `last_known_institutions.type`, the same fields under `affiliations.institution.*`, and `display_name.search`.

```python
page = await client.authors.search(
    {"last_known_institutions.id": "I193662353"},
    select=["id", "display_name"],
    page_size=3,
)
print(page.total)
for author in page.results:
    print(author.display_name)
```

```text
32242
Wei Wang
Anton L. Spek
Martin Lutz
```

## Fetch the works of an author

OpenAlex has no works-by-author join, so resolve the author first and filter works by `authorships.author.id`. The same pattern works with `filter={"authorships.orcid": orcid}`.

```python
async for work in client.works.iterate(
    {"authorships.author.id": "A5089275346"}, limit=5
):
    print(work.id, work.title)
```

## Fetch many authors at once

`batch_get()` fetches authors by OpenAlex id (`field="id"` is the default on `/authors`). Ids are deduplicated, split into chunks of 100 (OpenAlex's OR cap), and fetched concurrently. The result maps each normalized id to its `Author`; ids with no record are absent.

```python
authors = await client.authors.batch_get(["A5089275346", "A5023888"])
print({key: value.display_name for key, value in authors.items()})
```

```text
{'A5089275346': 'Antonio Luna G'}
```

`A5023888` had no record when we ran this, so it is missing from the result. The generic form is `client.authors.batch_get(ids, field="openalex")`.

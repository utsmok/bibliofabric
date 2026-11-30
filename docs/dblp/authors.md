---
title: "DBLP authors"
---

# Authors

`client.authors` reads `/search/author/api`, the person search of the DBLP
search API. It matches author and editor home pages; one hit maps to an
`Author` model built from the hit's `info` object.

## Search

```python
page = await client.authors.search(query="gerhard weikum")
author = page.results[0]
print(author.name, author.pid)  # Gerhard Weikum w/GerhardWeikum
```

The query prefix-matches the right-most term, so `wei` also matches
`weikum` and `weiss`; `Page.meta["completions"]` reports what the prefix
matched. Paging works like the publications search, with the `f` offset and
`h` page size and at most 100 hits per request.

## Author fields

| Field | Contents |
|---|---|
| `name` | the person's name as DBLP spells it (wire key `author`) |
| `pid` | the DBLP person id, for example `w/GerhardWeikum`, read from `url` |
| `url` | the person page URL, `https://dblp.org/pid/{pid}` |
| `notes` | list of `PersonNote` with `type` (`affiliation`, `award`, and so on), `label`, and `text` |

## What the resource does not have

`get`, `exists`, and `batch_get` raise `ConfigurationError`: DBLP has no
single-record JSON route for persons, and no route that reads several
persons by id. The person's XML home page (`/pid/{pid}.xml`) is a per-person
publication dump; this client does not read it. `select=` raises
`ConfigurationError` because DBLP has no field selection.

---
title: "DBLP venues"
---

# Venues

`client.venues` reads `/search/venue/api`, the venue search of the DBLP
search API. It matches journal and conference home pages; one hit maps to a
`Venue` model built from the hit's `info` object.

## Search

```python
page = await client.venues.search(query="sigmod")
print(page.total)  # 6
for venue in page.results:
    print(venue.acronym, venue.name)
```

The query prefix-matches the right-most term. Paging works like the other
search resources, with the `f` offset and `h` page size and at most 100
hits per request.

## Venue fields

| Field | Contents |
|---|---|
| `name` | the venue name as DBLP spells it (wire key `venue`) |
| `acronym` | the short form, for example `SIGMOD`; absent on journals |
| `type` | `"Conference or Workshop"` or `"Journal"` |
| `url` | the DBLP listing page of the venue, for example `https://dblp.org/db/conf/sigmod/index.html` |

## What the resource does not have

`get`, `exists`, and `batch_get` raise `ConfigurationError`: DBLP has no
single-record JSON route for venues and no route that reads several venues
by id. The venue listing pages the hits point to are HTML; this client does
not parse them. `select=` raises `ConfigurationError` because DBLP has no
field selection.

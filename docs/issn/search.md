---
title: "ISSN Portal: Free search"
---

# Free search

The Portal search at `https://portal.issn.org/search` answers a server-rendered HTML page for every `Accept` header and format parameter; there is no machine-readable variant. `client.records.search` fetches that page and parses the result rows with the standard library, so this resource is a scrape of the public search form, not an API. When the Portal changes its markup, the parser raises `APIError` with a body excerpt instead of returning guesses.

```python
import asyncio

from bibliofabric.issn import IssnClient


client = IssnClient()


async def main() -> None:
    async with client:
        page = await client.records.search("nature", media=["ta"], page_size=20)
        print("total:", page.total)
        for hit in page.results[:5]:
            print(" ", hit.issn, hit.medium, hit.medium_label, "-", hit.title)
        first = page.results[0]
        print("row fields:", first.issn_l, first.country_label, first.category_label)


asyncio.run(main())
```

```text
total: 3166
  0028-0836 ta Print - Nature (London)
  1548-7091 ta Print - Nature methods
  1087-0156 ta Print - Nature biotechnology (Print)
  1061-4036 ta Print - Nature genetics (Print)
  1637-8946 ta Print - Citoyen nature
row fields: 0028-0836 UNITED KINGDOM Confirmed record
```

`page.total` is the `data-hits` value of the result list and may be `None` when the page carries no total.

## Parameters

The parameters mirror the public search form. The `query` argument is required in practice. On 2026-11-29 a call with only filters (for example `iso_country=["CHE"]` alone) answered a page with no result list, which the parser reports as `APIError`. Pass a query, even a broad one, and narrow it with the filters.

| Parameter | Values | Notes |
|---|---|---|
| `query` | free text | The `search` field; also matches ISSNs |
| `fuzzy` | flag | The fuzzy search checkbox |
| `chinese_script` | flag | The Chinese script checkbox |
| `partner_repositories` | `kee`, `roa`, `tra` | Repeatable |
| `iso_country` | ISO 3166-1 alpha-3 codes | Repeatable |
| `media` | `ta` (print), `cr` (online) | Repeatable |
| `category` | `reg` (confirmed record) | Repeatable |
| `page`, `page_size` | `page_size` 20, 30, 50, 100 | Defaults 1 and 20 |
| `sort` | one value: `search score`, `title`, `country`, or `issn`, with `:asc`/`:desc` | |

Unknown `partner_repositories`, `media`, `category`, or `iso_country` values raise `ConfigurationError` before a request leaves the process; the Portal answers unknown values with an HTML page that carries no result list, so the client rejects them up front. `page_size` must be one of the form values 20, 30, 50, or 100, and `sort` must be a Portal field with an optional `:asc`/`:desc` order. The same checks run in `iterate` and `count`.

## Result rows

Each `SearchHit` carries what the row displays.

| Field | Content |
|---|---|
| `issn` | The record ISSN |
| `title` | The key title shown in the heading |
| `detail_path` | The link target under `/resource`, without the search session parameters |
| `issn_l`, `issn_h` | The ISSN-L and ISSN-H cluster identifiers |
| `medium`, `medium_label` | The medium code and its label, for example `ta` and `Print` |
| `country`, `country_label` | The country code and its label |
| `category`, `category_label` | The record badge, for example `reg` and `Confirmed record` |
| `cancelled_issns` | Cancelled ISSNs of the record |
| `other_media` | The sibling medium links of the cluster, each with `label` and `href` |

## Paging and counting

`count()` returns the total of one request, and `iterate()` accepts the same criteria and walks the pages one paced request at a time. It stops at `limit`, on an empty page, or when the `data-hits` total has been reached; `limit=0` yields nothing without a request and a negative limit raises `ConfigurationError`.

```python
total = await client.records.count(query="nature", iso_country=["CHE"])
print("swiss nature records:", total)

n = 0
async for hit in client.records.iterate("nature", media=["ta"], limit=25):
    n += 1
print("iterated:", n)
```

```text
swiss nature records: 1299
iterated: 25
```

Because `iterate` is an async iterator, `async for` consumes it directly, one paced request per page. The sync twin iterates the same way in a plain `for` loop.

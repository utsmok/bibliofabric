---
title: "ISSN Portal: Title Word Abbreviations"
---

# Title Word Abbreviations

The list of Title Word Abbreviations lives at `https://portal.issn.org/ltwa`. The page renders one HTML table per request, so `client.ltwa` reads that table with the standard library. The resource is a scrape of a public page, not a machine-readable API. The Portal's own `/ltwa-export` CSV route answered 502 Bad Gateway when probed on 2026-11-27 and is not wrapped.

```python
import asyncio

from bibliofabric.issn import IssnClient


client = IssnClient()


async def main() -> None:
    async with client:
        page = await client.ltwa.search(query="journal", languages=["eng"])
        print("page size:", len(page.results))
        for entry in page.results[:3]:
            print(" ", entry.word, "->", entry.abbreviation, f"({entry.language})")


asyncio.run(main())
```

```text
page size: 7
  journal -> J. (English)
  journal -> j. (English)
  journalist -> journal. (English)
```

## Parameters

| Parameter | Values | Notes |
|---|---|---|
| `search` | free text | Filters by word text |
| `languages` | ISO 639-2 codes, for example `ger`, `fra` | Repeatable |
| `page`, `page_size` | any page; 20 default | `page_size` must be 20, 30, 50, or 100 |
| `sort` | one value: `word` or `abbreviation`, with `:asc`/`:desc` | Default `word:asc` |
| `order` | `asc`, `desc` | Default `asc` |

The client validates the options before a request. `page_size` must be one of the sizes the table serves (20, 30, 50, or 100); any other value makes the Portal answer a page with an error alert and no rows. `sort` must be a Portal field with an optional `:asc`/`:desc` order. Rejected values raise `ConfigurationError` instead of a request.

## Rows

Each `LtwaEntry` holds `word`, `abbreviation`, and `language`. The Portal renders an empty abbreviation cell as the literal text `None`; the parser maps that cell to `None`.

```python
page = await client.ltwa.search(query="bio", languages=["ger"], page_size=20)
empty = [e for e in page.results if e.abbreviation is None]
print("rows without abbreviation:", len(empty))
```

```text
rows without abbreviation: 0
```

## Iterating the table

The page carries no total, so `client.ltwa.iterate(...)` stops on the first page without rows. Each page costs one paced request; `limit=0` yields nothing without a request and a negative limit raises `ConfigurationError`.

```python
n = 0
async for entry in client.ltwa.iterate(query="bio", languages=["ger"], limit=5):
    n += 1
    print("iter", entry.word, "->", entry.abbreviation or "(none)")
print("iterated:", n)
```

```text
iter biomedizin- -> biomed.
iterated: 1
```

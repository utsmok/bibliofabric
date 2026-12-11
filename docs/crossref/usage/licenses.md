---
title: "Crossref: Licenses"
---

# Licenses

`client.licenses` covers the `/licenses` list route, which lists the license URIs Crossref records carry. Crossref has no single-license route, so `licenses.get()` and `licenses.exists()` raise `ConfigurationError`.

The route accepts a plain `query`, but its answers are inconsistent upstream: `query=creative commons` matched 473 entries while the plain list serves about 30,000 (checked 2026-12-06; see [upstream quirks](../upstream-quirks.md#filters)). For targeted license lookups, use the `license.url`, `license.version`, and `license.delay` filters on works (see [Works](works.md#filter-works)).

```python
import asyncio

from bibliofabric.crossref import CrossrefClient


client = CrossrefClient()


async def main() -> None:
    async with client:
        page = await client.licenses.search(page_size=3)
        print("total:", page.total)
        for lic in page.results:
            print(" ", lic.url, lic.work_count)


asyncio.run(main())
```

```text
total: 29768
  HTTPS://CREATIVECOMMONS.ORG/LICENSES/BY/4.0/ 1
  Http://creativecommons.org/license/by-nc/4.0. 100
  Http://creativecommons.org/licenses/by-nc/4.0 2
```

License URIs arrive with inconsistent casing, so compare them case-insensitively.

`iterate()` pages with `offset` (Crossref does not support `cursor` on `/licenses`), and `collect()`, `first()`, and `count()` are available:

```python
n = 0
async for lic in client.licenses.iterate(page_size=100, limit=2):
    n += 1
print("iterated:", n)
```

```text
iterated: 2
```

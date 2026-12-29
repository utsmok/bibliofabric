---
title: "Figshare-hosted repositories"
---

# Figshare-hosted repositories

An institution that runs the Figshare platform serves the same routes on
its own host. Point the client at that host with `base_url`. 4TU.ResearchData
is one such repository.

```python
import asyncio

from bibliofabric.figshare import FigshareClient

BASE_URL = "https://data.4tu.nl/v2/"


async def main():
    async with FigshareClient(base_url=BASE_URL) as client:
        newest = await client.articles.latest(page_size=3)
        for row in newest.results:
            article = await client.articles.get(row.uuid or row.id)
            print(article.doi, article.title)

        dataset = await client.articles.get(
            "10.4121/10c96516-38ef-4a22-832c-7d33ac5d832f.v2"
        )
        print(dataset.uuid, len(dataset.files), "files")


asyncio.run(main())
```

Pass every DOI to `get()`. The client picks the path by the shape of the
DOI:

| DOI | What `get()` asks |
|---|---|
| `10.4121/<uuid>.v<n>` | `GET /articles/<uuid>`, the latest version |
| `10.4121/uuid:<uuid>` (the older form) | `GET /articles?doi=<doi>`, then the article by its numeric id |
| A bare UUID | `GET /articles/<uuid>` |

The list routes of 4TU answer `null` for `id` and carry the UUID in `uuid`,
so read the id for a follow-up call from `row.uuid or row.id`.

The client sends `Authorization: token <key>` only when a token is set.
4TU needs none for public reads. Its pace follows the Figshare settings
(`FIGSHARE_MAX_REQUESTS_PER_SECOND`, 0.9 by default).

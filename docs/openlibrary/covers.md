---
title: "Open Library covers"
---

# Covers

The covers service lives on its own host (`covers.openlibrary.org`) with its
own rate limits, so the client paces those requests in a separate rate class
(one request every 2 seconds by default, `OPENLIBRARY_RATE_LIMITS`). The
builders only build URLs; `download` performs the one request.

## Building URLs

```python
from bibliofabric.openlibrary import OpenLibrarySyncClient

with OpenLibrarySyncClient(mailto="you@example.org") as client:
    print(client.covers.by_isbn("9780451524935"))
    print(client.covers.by_cover_id(12649317, size="L"))
    print(client.covers.by_edition_olid("/books/OL37509862M"))
    print(client.covers.by_author_id("OL31353A", size="S"))
```

```text
https://covers.openlibrary.org/b/isbn/9780451524935-M.jpg?default=false
https://covers.openlibrary.org/b/id/12649317-L.jpg?default=false
https://covers.openlibrary.org/b/olid/OL37509862M-M.jpg?default=false
https://covers.openlibrary.org/a/olid/OL31353A-S.jpg?default=false
```

`size` is `S`, `M` (the default), or `L`; any other value raises
`ConfigurationError` without a request. Every builder sends
`?default=false` unless you pass `default=True`, so a missing cover answers
404 instead of a 1x1 transparent placeholder GIF that would download as a
successful image.

## From a record to its cover

`cover_url()` picks the best key a record offers: `Work` records use
`cover_i`, then the first entry of `covers`; `Edition` records use the first
entry of `covers`, then an ISBN.

```python
import asyncio
from pathlib import Path

from bibliofabric.openlibrary import OpenLibraryClient


async def main() -> None:
    async with OpenLibraryClient(mailto="you@example.org") as client:
        work = await client.works.get("OL45804W")
        print(client.covers.cover_url(work))

        path = await client.covers.download(
            client.covers.by_isbn("9780451524935"), Path("cover.jpg")
        )
        print(path, path.stat().st_size, "bytes")


asyncio.run(main())
```

`download(url, dest)` streams the image to a file the same way the other
clients download files: the bytes land in a temporary file next to `dest`
that replaces it only after the last chunk arrived, so an interrupted
download leaves no partial file.

A missing cover raises `NotFoundError` because the URL carries
`default=false`. Open Library asks bulk consumers to use the monthly data
dumps and to cache cover responses; do not loop `download` over a large
catalog.

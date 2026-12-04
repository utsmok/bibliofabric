---
title: "NASA ADS stored queries"
---

# Stored queries

The vault service stores a search query under a query id (`qid`) and runs it again later. The client wraps the two read routes: look up what a stored query contains, and execute it. Saving a query is the `POST /vault/query` write route and this client does not send it; store queries through your own `POST` call or the ADS tooling, then read and execute them here.

## Verification status

This page was written from the published OpenAPI service description (`vault.yaml` in the [adsabs-dev-api repository](https://github.com/adsabs/adsabs-dev-api), whose examples document both answers) without a live check, because no ADS token was available.

## Read a stored query

```python
import asyncio

from bibliofabric.nasads import NasAdsClient


async def main():
    async with NasAdsClient() as client:
        query = await client.vault.get("dcd173130bbbbb957eafd866baf38b2c")
        print(query.numfound, query.qid)
        print(query.query)


asyncio.run(main())
```

The `query` field holds the serialized JSON of the search parameters the query was stored with. `numfound` reflects the last execution and is current only right after the query was stored or executed. An unknown query id raises `NotFoundError`.

## Execute a stored query

```python
page = await client.vault.execute("dcd173130bbbbb957eafd866baf38b2c")
for record in page:
    print(record.id)
```

`vault.execute()` returns the same typed `Page` of records as a search. Paging, sorting, and filtering come from the stored query itself; pass `override={"rows": 25}` to replace parts of it, which the API reads from the documented `jsonobj` header.

## Reference

The full method and model list lives in [reference](reference.md).

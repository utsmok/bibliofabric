---
title: "Yiigle"
---

# Yiigle

The Yiigle client (`bibliofabric.yiigle`) searches the Chinese Medical
Journals full-text platform (中华医学期刊全文数据库, `www.yiigle.com`), the
article platform of the Chinese Medical Association's journal family. It
covers Chinese medical journals with titles, authors, abstracts, keywords,
DOIs, volume, issue, and pages, plus citation counts, read and download
counters, and access modes. Calls return typed Pydantic models through an
async client and a generated sync twin.

Yiigle carries no documented public API. This client speaks the JSON
endpoint behind the site's own search page, which the upstream quirks page
documents from observation. Treat it as an unofficial but stable interface.

## Terms of use

The site serves article metadata openly; full texts need an individual or
institutional subscription. The client reads only the search metadata and
paces itself to one request per second with two concurrent requests. Do not
use it to pull full texts or to sweep whole journals.

## Credentials

None. The search endpoint serves anonymous queries.

## Quick start

```python
import asyncio

from bibliofabric.yiigle import YiigleClient, search_terms


async def main() -> None:
    async with YiigleClient() as client:
        query = "(基层 OR 社区) 慢性病管理"
        print("words Yiigle sees:", search_terms(query))
        page = await client.works.search(query=query, page_size=10)
        print(page.total, "articles")
        for article in page.results:
            print(article.pub_year, article.title, f"[{article.journal}]")


asyncio.run(main())
```

The endpoint has no Boolean operators: it ANDs the whitespace-separated
words of the query across title, abstract, and keywords, and would search
the literal word `OR`. `search_terms` reduces a Boolean query to the words
that keep its meaning, one term per group, and drops `NOT` branches; a
query without operators passes through. `client.works.facets(query)` asks
the same endpoint for the facet counts of a query instead of records.

## Sync quick start

```python
from bibliofabric.yiigle import YiigleSyncClient

with YiigleSyncClient() as client:
    page = client.works.search(query="全科医学 培训", page_size=5)
    print(page.total)
```

## What the client covers

| Route | Resource | Methods |
|---|---|---|
|`POST /apiVue/search/searchList`|`client.works`|`search()`, `first()`, `count()`, `iterate()`, `collect()`, `facets()`|

`get()`, `exists()`, and `batch_get()` are refused without a request: the
endpoint has no record-by-id route and no id filter. Open the article's
`url` property in a browser instead; it builds the `rs.yiigle.com` article
page.

## Fields

`YiigleArticle` keeps the fields that carry data: `id`, `title`,
`title_en`, `journal`, `journal_en`, `pub_year`, `pub_date`, `volume`,
`issue`, `first_page`, `last_page`, `doi`, `issn`, `cited_by_count`,
`impact_factor`, `authors`, `keywords`, `doc_type` (the Chinese article
type such as 述评 or 综述), `abstract`, `abstract_en`, `column`, `oa_mode`,
`url`, `download_num`, and `read_num`. Titles and abstracts keep the light
HTML the API writes. The remaining row keys, among them scoring and
personalization fields, stay in `model_extra`.

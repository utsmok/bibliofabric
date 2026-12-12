---
title: "NSSD"
---

# NSSD

The NSSD client (`bibliofabric.nssd`) searches the National Social Sciences
Database (国家哲学社会科学文献中心, `www.ncpssd.cn`), the portal of the
National Philosophy and Social Science Documentation Center. It covers
Chinese social sciences and humanities literature: journal articles, theses,
conference papers, ancient books, and collected-journal (集刊) pieces, with
titles, authors, abstracts, and subject terms. Calls return typed Pydantic
models through an async client and a generated sync twin.

NSSD carries no documented public API. This client speaks the JSON endpoint
behind the portal's own search page, which the upstream quirks page
documents from observation. Treat it as an unofficial but stable interface.

## Terms of use

The portal is a free public service. Its copyright statement forbids
continuous, systematic, or bulk downloading, mirroring, and commercial use,
and asks that reused content attribute the author and name
国家哲学社会科学文献中心 (`https://www.ncpssd.org/`) as the source. The
client defaults to one request per second with two concurrent requests,
which fits per-query research use. Do not point it at whole-issue or
whole-journal sweeps.

## Credentials

None. The database serves anonymous queries.

## Quick start

```python
import asyncio

from bibliofabric.nssd import NssdClient


async def main() -> None:
    async with NssdClient() as client:
        page = await client.works.search(query="乡村振兴 AND 数字治理", page_size=10)
        print(page.total, "records")
        for record in page.results:
            print(record.years, record.title, f"[{record.journal}]")

        record = page.results[0]
        print(record.authors, record.doi, record.url)


asyncio.run(main())
```

The query is a plain Boolean query. `search_expression` turns it into the
field-coded expression the endpoint needs, and an expression that already
carries field codes passes through unchanged:

```python
from bibliofabric.nssd import search_expression

search_expression("乡村振兴 AND (数字治理 OR 智慧治理)")
# '(IKTE="乡村振兴" OR IKST="乡村振兴" OR IKSE="乡村振兴") AND '
# '((IKTE="数字治理" OR IKST="数字治理" OR IKSE="数字治理") OR ...)'
```

A bare word reaches no record: the endpoint answers `total: 0` for queries
without field codes, which is why the client codes every term for you.

## Sync quick start

```python
from bibliofabric.nssd import NssdSyncClient

with NssdSyncClient() as client:
    page = client.works.search(query="乡村治理", page_size=5)
    print(page.total)
```

## What the client covers

| Route | Resource | Methods |
|---|---|---|
|`POST /searchHandler/search`|`client.works`|`search()`, `first()`, `count()`, `iterate()`, `collect()`|

`get()`, `exists()`, and `batch_get()` are refused without a request: the
endpoint has no record-by-id route and no id filter. Open the record's
`url` property in a browser instead; it builds the landing page of the
portal.

## Fields

`NssdArticle` keeps the fields that carry data: `id`, `title`, `title_en`,
`creator` (the raw author string; `authors` gives the bare names),
`institutions`, `journal`, `years`, `date`, `volume`, `issue`,
`first_page`, `last_page`, `doi`, `issn`, `isbn`, `subject`,
`subject_terms`, `keywords_en`, `abstract`, `abstract_en`, `language`,
`article_type`, `funding`, `classification`, and `range`. The roughly
eighty remaining keys of a row, among them the highlight copies (`ik_*`)
and PDF paths, stay in `model_extra`.

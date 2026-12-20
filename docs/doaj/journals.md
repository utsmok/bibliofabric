---
title: "DOAJ: Journals"
---

# Journals

`client.journals` queries `/api/v4/search/journals/{query}` and `/api/v4/journals/{id}` and returns `Journal` models. DOAJ has no journal listing route, so searches and the ISSN lookup go through the search route; one query reaches at most 1,000 records, and a full harvest uses the [CSV export](#every-journal-as-csv).

```python
from bibliofabric.doaj import DoajClient

client = DoajClient()
```

Later blocks reuse this `client`. In your own scripts, open it with
`async with DoajClient() as client:` so that the HTTP session closes. The sync
twin `DoajSyncClient` runs the same calls without `await`.

## Get one journal by ISSN

```python
journal = await client.journals.get("1932-6203")
print(journal.title, "-", journal.publisher_name, journal.issns)
```

```text
PLoS ONE - Public Library of Science (PLoS) ['1932-6203']
```

`get()` runs the search route with the `issn:` clause and accepts the grouped (`1932-6203`), the compact (`19326203`), and the printed (`ISSN 1932-6203`) spelling, an ISSN URL such as `https://portal.issn.org/resource/ISSN/1932-6203`, and the public DOAJ journal page `https://doaj.org/toc/1932-6203`. The clause matches the print and the electronic ISSN, because DOAJ indexes both in one field. An ISSN that no journal carries raises `NotFoundError`, and `exists()` returns `False` for it.

## Get one journal by record id or URL

```python
full = await client.journals.get(journal.id)
print(
    full.id,
    "|",
    full.es_type,
    "|",
    full.admin.in_doaj if full.admin else None,
    "|",
    full.last_manual_update,
)
```

```text
2fdf1470373343b7bd4f825179c685f5 | journal | True | 2026-02-24T15:59:14Z
```

`get()` dispatches by the shape of its argument: an ISSN in any accepted spelling runs the search route shown above; a `doaj.org/journal/` URL or a bare record id runs the record route. The record holds the fields of a search result plus `es_type`, `last_manual_update`, and `in_doaj` inside `admin`. An id without a record raises `NotFoundError`.

## Search

```python
page = await client.journals.search(query='license:"CC BY"', page_size=3)
print(page.total, "journals")
for journal in page.results:
    print(" ", journal.issns, journal.title)
```

```text
12396 journals
  ['2353-1266', '2449-7983'] Społeczeństwo, Edukacja, Język
  ['0716-8039', '0719-0581'] Revista de Psicología
  ['2731-3395'] Communications Engineering
```

`page.results` holds up to `page_size` records, `page.total` is the matched count, and `page.meta` carries the envelope (`pageSize`, `timestamp`, `query`, and the `last`/`next`/`prev` URLs). The query is an Elasticsearch query string: the short field names are `title`, `issn`, `publisher`, and `license`, `AND`/`OR`/`ANDNOT` and quoted phrases combine clauses, and wildcards, fuzzy, and regex syntax answer HTTP 400.

DOAJ serves at most 1,000 records of one query. An explicit `search(page=...)` whose window crosses the cap raises `ConfigurationError` before a request goes out. `iterate()` and `collect()` stop cleanly at the cap instead: they yield the first 1,000 records, log one warning, and end, so a loop never dies mid-way. Call `count()` first when you need to know whether results are truncated. For the whole registry use `download_csv()`.

## Sort

```python
page = await client.journals.search(
    query="title:climate", sort="title:asc", page_size=3
)
for journal in page.results:
    print(journal.title)
```

```text
Advances in Climate Change Research
African Journal of Climate Law and Justice
Climate Change Ecology
```

`sort=` takes `field` or `field:direction` (`asc` is the default), and sorting by `created_date` works too. The dot notation `bibjson.title:asc` answers HTTP 400 even though some older DOAJ pages suggest it; use the short name. An unknown sort field also answers 400. Sorting a match-all query (`*`) fails the same way, so keep a query when you sort.

## Every journal as CSV

DOAJ publishes a CSV export of every journal at `https://doaj.org/csv`, which redirects to a file on Amazon S3. The file holds every journal in 52 columns and is about 26 MB. `download_csv()` streams it to a file, and `iter_journal_csv()` reads it row by row:

```python
from bibliofabric.doaj import iter_journal_csv

path = await client.journals.download_csv("/tmp/doaj_journals.csv")
rows = 0
for row in iter_journal_csv(path):
    if rows == 0:
        print(
            row["Journal title"],
            "|",
            row["Journal EISSN (online version)"],
            "|",
            row["Publisher"],
        )
    rows += 1
print(rows, "rows")
```

```text
International Journal of Applied Science and Engineering | 1727-7841 | Chaoyang University of Technology
23674 rows
```

Each row is a dict keyed by the column headers as DOAJ writes them, and every value is a string. The headers are the contract: `Journal title`; `Journal URL`; `URL in DOAJ`; `When did the journal start to publish all content using an open license?`; `Alternative title`; `Journal ISSN (print version)`; `Journal EISSN (online version)`; `Keywords`; `Languages in which the journal accepts manuscripts`; `Publisher`; `Country of publisher`; `Other organisation`; `Country of other organisation`; `Journal license`; `License attributes`; `URL for license terms`; `Machine-readable CC licensing information embedded or displayed in articles`; `Author holds copyright without restrictions`; `Copyright information URL`; `Review process`; `Review process information URL`; `Journal plagiarism screening policy`; `URL for journal's aims & scope`; `URL for the Editorial Board page`; `URL for journal's instructions for authors`; `Average number of weeks between article submission and publication`; `APC`; `APC information URL`; `APC amount`; `Journal waiver policy (for developing country authors etc)`; `Waiver policy information URL`; `Has other fees`; `Other fees information URL`; `Preservation Services`; `Preservation Service: national library`; `Preservation information URL`; `Deposit policy directory`; `URL for deposit policy`; `Persistent article identifiers`; `Does the journal comply to DOAJ's definition of open access?`; `Continues`; `Continued By`; `LCC Codes`; `Subscribe to Open`; `Mirror Journal`; `Open Journals Collective`; `Subjects`; `Added on Date`; `Last updated Date`; `Last Full Review Date`; `Number of Article Records`; `Most Recent Article Added`. A misspelled key fails with a `KeyError` at the use site; treat the headers above as the stable contract. `download_csv()` writes to a temporary file next to the destination and replaces it only when the last chunk arrives, so an interrupted download leaves no partial file. The full journal and article data dumps are not public: DOAJ grants access case by case, and the dump routes answer 401 without it.

## Typed rows

`iter_journal_csv_rows()` walks the same file and yields `JournalCsvRow` models instead of dicts. Fields with plain names map the awkward headers: `title`, `issn`, `eissn`, `publisher`, `license`, `subscribe_to_open`, `mirror_journal`, `open_journals_collective`, `last_full_review_date`, `number_of_article_records`, and the rest are in the [API reference](reference.md). Columns without a field stay available on the row as extras, so no data is lost:

```python
from bibliofabric.doaj import iter_journal_csv_rows

rows = 0
for row in iter_journal_csv_rows("/tmp/doaj_journals.csv"):
    if row.subscribe_to_open:
        print(
            row.title,
            "|",
            row.issn,
            "|",
            row.eissn,
            "|",
            row.license,
            "|",
            row.last_full_review_date,
        )
        break
```

```text
Commentarii Mathematici Helvetici | 0010-2571 | 1420-8946 | CC BY | 2025-03-07
```

Read a journal's booleans straight off the model: `subscribe_to_open` marks Subscribe to Open memberships, `mirror_journal` marks a mirror journal that continues a title DOAJ delisted, and `open_journals_collective` marks OJC-backed journals.

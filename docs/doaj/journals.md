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

## Get one journal by record id

```python
full = await client.journals.get_by_id(journal.id)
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

`get_by_id()` runs the record route with the DOAJ record id that every search result carries as `id`. The id can be pasted as a `doaj.org` URL; the client takes its last path segment. The record holds the fields of a search result plus `es_type`, `last_manual_update`, and `in_doaj` inside `admin`. An id without a record raises `NotFoundError`. An ISSN or a DOI is not a record id: passing one raises `ConfigurationError` that points to `get()`.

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

`page.results` holds up to `page_size` records, `page.total` is the matched count, and `page.meta` carries the envelope (`pageSize`, `timestamp`, `query`, and the `last`/`next`/`prev` URLs). The query is an Elasticsearch query string: the short field names are `title`, `issn`, `publisher`, and `license`, `AND`/`OR`/`ANDNOT` and quoted phrases combine clauses, and wildcards, fuzzy, and regex syntax answer HTTP 400. `iterate()`, `collect()`, `first()`, and `count()` build on the same route; a page beyond the 1,000-record cap raises `ConfigurationError` before a request goes out.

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

`sort=` takes `field` or `field:direction` (`asc` is the default), and sorting by `created_date` works too. On 2026-11-29, the dot notation `bibjson.title:asc` answered HTTP 400 even though some older DOAJ pages suggest it; use the short name. An unknown sort field also answers 400. Sorting a match-all query (`*`) fails the same way, so keep a query when you sort.

## Every journal as CSV

DOAJ publishes a CSV export of every journal at `https://doaj.org/csv`, which redirects to a file on Amazon S3. On 2026-11-29 it held 23,674 journals in 52 columns and was about 26 MB. `download_csv()` streams it to a file, and `iter_journal_csv()` reads it row by row:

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

Each row is a dict keyed by the column headers as DOAJ writes them, and every value is a string. `download_csv()` writes to a temporary file next to the destination and replaces it only when the last chunk arrives, so an interrupted download leaves no partial file. The full journal and article data dumps are not public: DOAJ grants access case by case, and the dump routes answer 401 without it.

---
title: "DOAJ: Articles"
---

# Articles

`client.articles` queries `/api/v4/search/articles/{query}` and `/api/v4/articles/{id}` and returns `Article` models. The index holds about 14 million articles, but like every DOAJ route the search serves at most 1,000 records per query. There is no public way to harvest every article: the full data dumps are given out case by case after a request to DOAJ, and only the journal CSV on the [public data dump](https://doaj.org/docs/public-data-dump/) page is open.

```python
from bibliofabric.doaj import DoajClient

client = DoajClient()
```

Later blocks reuse this `client`. In your own scripts, open it with
`async with DoajClient() as client:` so that the HTTP session closes. The sync
twin `DoajSyncClient` runs the same calls without `await`.

## Get one article by DOI

```python
article = await client.articles.get("10.3389/fpubh.2020.00115")
print(article.title, f"({article.bibjson.year})", article.doi)
```

```text
Hunger in Vulnerable Families in Southeastern Europe: Associations With Mental Health and Violence (2020) 10.3389/fpubh.2020.00115
```

`get()` runs the search route with the `doi:` clause and accepts a bare DOI and a DOI URL (`https://doi.org/10.3389/fpubh.2020.00115`). DOAJ answers a DOI without a record with an envelope of zero results, which the client turns into `NotFoundError`; `exists()` returns `False` for it.

## Get one article by record id or URL

```python
full = await client.articles.get(article.id)
print(full.id, "|", full.es_type, "|", full.admin.in_doaj if full.admin else None)
```

```text
57dfae3d0df24509a5f65fc0498f72fc | article | True
```

`get()` dispatches by the shape of its argument: a DOI or a DOI URL runs the search route shown above; any other `doaj.org/article/` URL or bare record id runs the record route. The record holds the fields of a search result plus `es_type` and an `admin` block with `in_doaj` and `publisher_record_id`, and `title`, `doi`, `issns`, `journal_title`, `year`, and `abstract` as plain properties. An id without a record raises `NotFoundError`.

## The record model

| Field | Content |
|---|---|
| `id` | The DOAJ record id |
| `title` | `bibjson.title` |
| `doi` | The DOI from `bibjson.identifier`, or `None` |
| `issns` | The ISSNs of the publishing journal |
| `bibjson` | The full article metadata; see below |
| `admin` | `in_doaj` and `publisher_record_id` on records from the record route, `None` on search results |
| `created_date`, `last_updated` | Record timestamps |
| `es_type` | `article` on records from the record route, `None` on search results |

Selected `bibjson` fields:

| Field | Content |
|---|---|
| `title`, `abstract` | Title and abstract text |
| `author` | Entries with `name`, `affiliation`, and `orcid` |
| `identifier` | Entries with `type` (`doi`, `eissn`, `pissn`) and `id` |
| `journal` | The journal block: `title`, `publisher` (a plain string), `country`, `language`, `issns`, `volume`, `number` |
| `link` | Entries with `type` (`fulltext`, `abstract`), `url`, and `content_type` (`PDF`, `HTML`, `ePUB`, `XML`) |
| `year`, `month` | Publication date as strings |
| `keywords`, `subject` | Keywords and LCC classification entries |

Fields DOAJ adds later are kept in `model_extra`.

## Search

```python
page = await client.articles.search(
    query='title:"food insecurity" AND bibjson.year:2020', page_size=3
)
print(page.total, "articles")
for article in page.results:
    print(" ", article.doi, "|", article.title)
```

```text
93 articles
  10.5304/jafscd.2020.101.030 | The impact of the COVID-19 pandemic on food insecurity
  10.1016/j.ssaho.2020.100029 | Food insecurity dynamics in India: A synthetic panel approach
  10.18502/ijps.v15i2.2684 | The Relationship between Household Food Insecurity and Depressive Symptoms among Pregnant Women: A Cross Sectional Study
```

The query is an Elasticsearch query string. The short field names are `title`, `doi`, `issn`, `publisher`, and `abstract`; the year has no short name, so filter with `bibjson.year` as above. `iterate()`, `collect()`, `first()`, and `count()` behave as on the [journals page](journals.md), with the same 1,000-record cap, and `select=` raises `ConfigurationError` because DOAJ has no field selection.

---
title: "OpenAIRE: Research products"
---

# Research products

`client.research_products` queries `/v4/research-products` and `/v3/research-products/{id}`. It supports the shared operations (`get`, `exists`, `search`, `iterate`, `collect`, `first`, `count`, `batch_get`) plus DOI batch lookups, author lookup, sparse `select` fetches, and aggregations. All criteria go into one V4 `filter` expression; the [search guide](../../guide/search.md) explains the shared `search()` parameters.

```python
from bibliofabric.openaire import OpenAireClient, ResearchProductsFilters

client = OpenAireClient()
```

Later blocks reuse this `client`. In your own scripts, open it with
`async with OpenAireClient() as client:` so that the HTTP session closes.

```python
page = await client.research_products.search(
    ResearchProductsFilters(type="publication"),
    query="graph neural networks",
    sort="citation_count:desc",
    select=["id", "mainTitle", "publicationDate"],
    page_size=5,
)
print(page.total, "matches")
for product in page.results:
    print(" ", product.id, product.main_title)
```

```text
44767 matches
  doi_dedup___::cef12b4a52244e7456fb1dcbcd8a5d9d Gradient-based learning applied to document recognition
  doi_dedup___::a0c02a0ba22183953a4deddff4738560 Collective dynamics of 'small-world' networks
  doi_dedup___::ae86d16a4c4f67877910df36e47154c5 A Comprehensive Survey on Graph Neural Networks
  doi_dedup___::fc9f4a064643ba6a9201bc6a7528befa Dynamic Graph CNN for Learning on Point Clouds
  doi_dedup___::271d5ba210907c14539f8015e8c64702 Graph neural networks: A review of methods and applications
```

The output is trimmed to five rows and sorted by citation count.

`search()` returns one `Page`: `page.results` (list of `ResearchProduct`), `page.total` (the `numFound` header value), `page.next_cursor`, and `page.meta`. Sort fields are `relevance`, `publication_date`, `date_of_collection`, `citation_count`, `influence`, `popularity`, and `impulse`; anything else raises `ConfigurationError` before a request goes out.

## Filter criteria

Each set field of `ResearchProductsFilters` becomes one `field:value` entry. A list value joins with `|` (OR within the field), fields combine with AND, a leading `!` negates, and `>` and `<` compare on numeric and date fields:

```python
from bibliofabric.openaire import ResearchProductsFilters

filters = ResearchProductsFilters(
    subjects_subject_value=["chemistry", "biology"],
    # subjects.subject.value:chemistry|biology
    indicators_citation_impact_citation_count=">100",
    # indicators.citationImpact.citationCount:>100
    open_access_color="!gold",  # openAccessColor:!gold
    from_publication_date="2024-01-01",  # fromPublicationDate:2024-01-01
)
page = await client.research_products.search(filters, page_size=5)
```

Python names are the wire names lower-snake-cased: dots and camelCase humps become underscores, so `funding_funder_shortname` sends `funding.funder.shortname` and `authors_pid_id_orcid` sends `authors.pid.id.orcid` (the one exception is `default_search`, because `default` is a Python keyword). Plain dictionaries work the same way and carry the wire names themselves, so `search({"type": "dataset", "language": "!ger"})` is equivalent. The [filter models](../reference.md#filters) list every field.

## Page through every match

`iterate()` walks all matches at 100 per page and stops when the API stops returning `nextCursor`:

```python
count = 0
async for product in client.research_products.iterate(
    ResearchProductsFilters(type="dataset"), limit=500
):
    count += 1
print(count)
```

```text
500
```

Pass `on_page(number, next_cursor)` to checkpoint progress, and feed a saved cursor back through `cursor=` to resume an interrupted harvest. The [paging guide](../../guide/paging.md) shows both.

## Get one product

```python
product = await client.research_products.get("10.1038/nature12373")
print(
    product.id, "|", product.mainTitle, "|", product.publicationDate, "|", product.type
)
```

```text
doi_dedup___::f1fa2076e55135dec9460db8704912d7 | Nanometre-scale thermometry in a living cell | 2013-07-31 | publication
```

A DOI-shaped id (bare or a `https://doi.org/` URL) resolves through the `pids.value` filter (the API dropped its predecessor `ids.doi` in December 2026); an internal id (`doi_dedup___::...`) reads the V3 by-id route with its colons unencoded. A DOI without a record raises `NotFoundError`.

## Fetch many products

`batch_get_by_doi()` fetches many DOIs in chunks of 50 as OR expressions, normalizing each value, and returns a dict keyed by the bare lowercased DOI. DOIs without a record are absent:

```python
found = await client.research_products.batch_get_by_doi(
    ["https://doi.org/10.1038/nature12373", "10.7717/peerj.4375"]
)
for doi, product in sorted(found.items()):
    print(doi, "->", product.main_title)
```

```text
10.1038/nature12373 -> Nanometre-scale thermometry in a living cell
10.7717/peerj.4375 -> THE STATE OF OA: A LARGE-SCALE ANALYSIS OF THE PREVALENCE AND IMPACT OF OPEN ACCESS ARTICLES
```

`batch_get(ids)` does the same for internal ids. To fetch only some fields of records you already know by id, pass `select` to `batch_get`, so that the response carries just those fields:

```python
records = await client.research_products.batch_get(
    [
        "doi_dedup___::f1fa2076e55135dec9460db8704912d7",
        "doi_dedup___::8f77c3be57b463ad4ce83ec39d41d94c",
    ],
    select=["id", "mainTitle", "type"],
)
for record in records.values():
    print(record.type, record.id, record.main_title)
```

```text
publication doi_dedup___::8f77c3be57b463ad4ce83ec39d41d94c THE STATE OF OA: A LARGE-SCALE ANALYSIS OF THE PREVALENCE AND IMPACT OF OPEN ACCESS ARTICLES
publication doi_dedup___::f1fa2076e55135dec9460db8704912d7 Nanometre-scale thermometry in a living cell
```

Records carry only the requested fields, so this is the cheap way to enrich local rows; unknown field names are the caller's responsibility.

## Works of one author

`by_orcid()` accepts any ORCID spelling (bare, dashed, or an `https://orcid.org/` URL), sends the `authors.pid.id.orcid` filter with the hyphenated form, and paginates by cursor when `limit` exceeds 100:

```python
works = await client.research_products.by_orcid("0000-0001-6966-0814", limit=3)
for product in works:
    print(product.main_title)
```

```text
The Chemistry Development Kit
nmrML: an XML-based open standard for NMR data storage and exchange
MetaboLights: Metabolomics data repository and the metabolomics workbench query
```

## Counts and aggregations

`facets()` returns facet counts per field (`{field: {value: count}}`). It requests records plus aggregations, so bound it with `page_size`:

```python
facets = await client.research_products.facets("type")
print(facets)

facets = await client.research_products.facets("type", "accessRight", page_size=1)
print(facets["accessRight"])
```

```text
{'publication': 242651354, 'dataset': 113107114, 'other': 43503526, 'software': 1390814}
{'unspecified': 187972772, 'Open Access': 149651374, 'Closed Access': 58567233}
```

Facet totals come from a different aggregation path than a plain search, so treat them as a distribution (see [upstream quirks](../upstream-quirks.md)). Only some fields are facetable; an unknown name answers HTTP 400.

## Relations between products

`relations()`, `iterate_relations()`, and `relation_types()` use the separate Graph links route; see [Links](links.md).

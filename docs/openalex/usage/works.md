---
title: "OpenAlex: Works"
---

# Works

`client.works` talks to the `/works` endpoint and returns `Work` models. This page shows the calls a works-based project needs: lookups, searches, iteration, batches, PDF links, the citation graph, samples, and group counts. Paging, sorting, and `select=` work the same on every resource; they are explained in [paging](../../guide/paging.md) and [search](../../guide/search.md). Later blocks reuse the `client` from the first block.

```python
from bibliofabric.openalex import OpenAlexClient

client = OpenAlexClient()
```

```python
work = await client.works.get("W2741809807")
print(work.title, f"({work.publication_year})")
```

```text
The state of OA: a large-scale analysis of the prevalence and impact of Open Access articles (2018)
```

## Get a work by id

`get()` accepts bare OpenAlex ids (`W2741809807`), full URLs (`https://openalex.org/W2741809807`), and external ids: DOIs (`10.7717/peerj.4375` or `https://doi.org/10.7717/peerj.4375`), PMIDs (`pmid:29456894` or a bare PMID number), and PMCIDs. The client normalizes all of them before the request. DOI lookups go out with the `doi:` prefix, because OpenAlex serves those singleton requests free of charge.

```python
work = await client.works.get("10.7717/peerj.4375")
print(work.id)
```

```text
https://openalex.org/W2741809807
```

An unknown id raises `NotFoundError`; see [errors, retries, and rate limits](../upstream-quirks.md#errors-retries-and-rate-limits).

## Search with filters

`search()` takes a filter model or dict, a free-text `query`, `sort=`, `select=`, and paging arguments. `WorksFilters` covers the common filters; every model also accepts extra fields, so a filter the model lacks still works as a dict key.

```python
from bibliofabric.openalex import WorksFilters

filters = WorksFilters(publication_year=2024, is_oa=True)
page = await client.works.search(
    filters,
    query="photosynthesis",
    sort="cited_by_count:desc",
    select=["id", "title", "cited_by_count"],
    page_size=3,
)
print(page.total)
for work in page.results:
    print(work.title)
```

```text
52625
Photosynthesis Responses to the Infection with Plant Pathogens
Focus on photosynthesis
Perspectives on improving photosynthesis to increase crop yield
```

`search()` returns one `Page[Work]`: `page.results`, `page.total` (the `meta.count` value), `page.next_cursor` when OpenAlex sends one, and `page.meta` with the remaining envelope fields. The default page size is 25, and OpenAlex accepts at most 100.

Common `WorksFilters` fields include `publication_year`, `is_oa`, `doi`, `cites`, `cited_by`, `related_to`, dot-notation fields such as `authorships.author.id` and `primary_location.source.id`, and the part-of filters `has_parent_work`, `parent_works.id`, `parent_works.link_type`, `lineage`, and `child_works_count`. Booleans serialize lowercase (`is_oa:true`), list values join into `|` OR groups of at most 100, and DOI-valued filters are normalized before the request. The full model is in the [API reference](../reference.md).

## Corpus controls

Three works-only query parameters select which records the search returns. They travel as arguments, not filters:

```python
page = await client.works.search(filters, corpus="expansion")
page = await client.works.search(filters, include_parts=True, include_pulled=True)
```

`corpus` takes `core` (the upstream default, without pulled works and components), `expansion` (the expansion set), or `all`; any other value raises `ConfigurationError` before a request is sent. The rule that leaves components out of the default view changes on 7 December 2026 ([the announcement](https://help.openalex.org/api/deprecations/#part-of-link-types-subwork-component-and-data-series)); [upstream quirks](../upstream-quirks.md) records the details. `rerank=True` reorders the top 100 of a relevance-sorted search. It costs 10 extra credits and needs the relevance sort that a `query` gives you, and the response reports whether it applied:

```python
page = await client.works.search(query="photosynthesis", rerank=True)
print(page.meta.get("reranked"), page.meta.get("rerank_reason"))
```

`rerank_reason` names the cause when reranking was skipped, for example `"search_busy"`.

## Page through every match

`iterate()` pages with cursors at `per_page=100` and yields `Work` objects. It takes `limit`, an `on_page(page_number, next_cursor)` callback for checkpointing, and `on_error="skip"` to drop records that fail validation. Cursor paging past the first page needs an API key; without one the follow-up request fails with an `AuthError` that names `OPENALEX_API_KEY`.

```python
async for work in client.works.iterate(
    {"authorships.author.id": "A5089275346"}, limit=2
):
    print(work.id, work.title)
```

```text
https://openalex.org/W1985572889 Effects of the toxic dinofallagellate, Gymnodinium catenatum...
https://openalex.org/W1945925747 Efecto de Debaryomyces hansenii en la respuesta antioxidante...
```

`collect()` runs the same walk and returns a list, bounded by `limit`.

## Count matches cheaply

`count()` sends `per_page=1` with `select=id`, so the request carries no record payloads:

```python
total = await client.works.count({"is_oa": True, "publication_year": 2024})
print(total)
```

```text
7058164
```

## Fetch many works at once

`batch_get_by_doi()` fetches a list of works as pipe-joined OR filters, chunked into groups of 100 (OpenAlex's OR cap) and requested concurrently. It returns a `dict` keyed by the normalized id, and records that do not exist are absent from it. `batch_get(ids, field=..., batch_size=...)` is the generic form for other fields such as `pmid` or OpenAlex ids (`field="id"`).

```python
works = await client.works.batch_get_by_doi(
    ["10.7717/peerj.4375", "https://doi.org/10.1038/nature12373"]
)
for doi, work in works.items():
    print(doi, "->", work.title)
```

```text
10.1038/nature12373 -> Nanometre-scale thermometry in a living cell
10.7717/peerj.4375 -> The state of OA: a large-scale analysis of the prevalence and impact of Open Access articles
```

Passing more than 100 values in one filter raises `ConfigurationError` before any request.

## Get PDF links

To search only works that carry a full-text PDF, set `has_content_pdf` in the filter model; `has_content_grobid_xml` does the same for GROBID full text:

```python
page = await client.works.search(
    WorksFilters(has_content_pdf=True),
    query="crispr",
    select=["id", "title"],
    page_size=1,
)
print(page.total)
```

```text
372000
```

`oa_pdf_urls()` fetches the work once and returns the PDF URLs of its copies as `list[str]`, best candidate first. Open-access locations (`is_oa`) come before the rest, the published version of record (`version="publishedVersion"`) comes before accepted and submitted versions, and repository hosts come before other hosts. Copies that tie keep the order `best_oa_location`, `primary_location`, then `locations` as the API lists them. Locations without a `pdf_url` are left out, and a URL that several copies share appears once. The closed copies at the end usually need a subscription. The result is `[]` when no location carries a PDF. OpenAlex's own paid PDF copies (`work.content_urls.pdf`) are not included; the next three sections cover those.

```python
urls = await client.works.oa_pdf_urls("10.7717/peerj.4375")
print(len(urls), urls[0])
```

```text
2 https://pmc.ncbi.nlm.nih.gov/articles/PMC5815332/pdf/
```

## Check which DOIs OpenAlex sells a PDF for

OpenAlex sells PDFs of paywalled papers through its content API, and each download spends the budget of your key. `paid_pdf_availability()` tells you which of a list of DOIs it holds. It asks with `filter=doi:a|b|c` and `select=id,doi,type,has_content,primary_location`, 50 DOIs per request, and requests the chunks concurrently. Each request costs one list call ($0.0001, checked on 28 December 2026).

```python
rows = await client.works.paid_pdf_availability(
    ["10.7717/peerj.4375", "10.1016/j.jclinepi.2021.02.003", "10.1000/does-not-exist"]
)
for row in rows:
    print(row.doi, row.type, row.has_content, row.id)
```

```text
10.1016/j.jclinepi.2021.02.003 review True https://openalex.org/W3126226315
10.7717/peerj.4375 article True https://openalex.org/W2741809807
```

The answer is a `list[PaidPdfAvailability]`. `doi` is the normalized DOI you asked for, `id` is the work id that `buy_content_pdf()` takes, `type` is the OpenAlex work type, `journal` is the display name of the primary location's source, and `has_content` is `True` when OpenAlex sells a PDF of the work. A DOI OpenAlex does not know is absent from the list, so index the list by `doi` and read a missing DOI as "not sold". A DOI that OpenAlex lists under two works reports the record that comes last in the answer.

## Buy a PDF from OpenAlex

`buy_content_pdf()` downloads the PDF OpenAlex sells for one work and returns its bytes. Each successful call spends one `content` download of the key's budget (USD 0.01 when fetchpdf checked on 5 December 2026), so ask the user first and read [the budget](../index.md#budget-and-rate-limit) before a long run:

```python
from pathlib import Path

status = await client.rate_limit()
if status.can_afford(1, "content"):
    pdf = await client.works.buy_content_pdf("W2741809807")
    Path("W2741809807.pdf").write_bytes(pdf)
```

Four rules keep the call from costing more than you meant to spend:

- `work_id` is the OpenAlex work id (`W2741809807`, with or without the `https://openalex.org/` prefix). The content endpoint does not resolve DOIs, so a DOI raises `ConfigurationError` before any request. Take the id from `paid_pdf_availability()` or `work.id`.
- The key travels as the `api_key` query parameter, because the endpoint reads no header. The call uses the key of the client unless you pass `api_key`. A client on the default query scheme sends its own key with every request, so it rejects an `api_key` other than its own. Pass `api_key` with a keyless client (`OpenAlexClient(api_key="")`) or one built with `auth_scheme="bearer"`.
- OpenAlex answers a request it cannot serve with a 4xx or 5xx. That costs nothing and raises the usual error (`NotFoundError`, `AuthError`, or `RateLimitError`). A 429 whose body says `reason: "daily_budget"` means the key has nothing left today, and the client does not retry it.
- A 200 whose body does not start with `%PDF` raises `APIError`. With caching on, a second call for the same work is served from the cache and costs nothing.

## Leave out the work types that are not papers

OpenAlex sells a PDF for every record that has one, and a record is not always a paper. `paid_pdf_availability()` reports every record it finds, so filter on `type` before you buy. fetchpdf kept a list of the types whose PDF was never the paper you wanted. In one run of 27 purchases, 7 of the 12 files it discarded afterwards came from the first two rows of this table:

| `type` | What the record holds |
|---|---|
| `supplementary-materials` | supplementary material |
| `peer-review` | a peer-review report or an author response |
| `paratext` | front matter: covers and contents pages |
| `dataset` | a dataset |
| `reference-entry` | an encyclopedia or reference entry |
| `libguides` | a library guide |
| `grant` | a grant |
| `other` | OpenAlex's catch-all for anything else |

APA registers supplements under the DOI of the article plus `.supp` (for example `10.1037/xge0001886.supp`), so a supplement DOI names its parent. `erratum` and `retraction` are not on the list on purpose. Both carry their own DOI, and OpenAlex's PDF for them is the notice itself.

```python
NOT_PAPERS = {
    "supplementary-materials",
    "peer-review",
    "paratext",
    "dataset",
    "reference-entry",
    "libguides",
    "grant",
    "other",
}
dois = ["10.7717/peerj.4375", "10.1016/j.jclinepi.2021.02.003"]
rows = await client.works.paid_pdf_availability(dois)
offers = [row for row in rows if row.has_content and row.type not in NOT_PAPERS]
```

## Follow the citation graph

`citing()` runs a cursor query with `filter=cites:<id>` and collects up to `limit` works that cite the seed. `referenced()` fetches the work once, reads its `referenced_works` list, and batch-fetches up to `limit` targets:

```python
citing = await client.works.citing("W2741809807", limit=3)
refs = await client.works.referenced("W2741809807", limit=3)
print(len(citing), len(refs))
```

```text
3 3
```

For the typed edges with their link types, use [links](links.md) instead.

## Draw a random sample

`sample(sample_size=n)` sends `sample=n` (at most 10,000) and an optional `seed` for reproducible draws. `sample()` exists on every resource client; the works version also accepts `corpus`, `include_parts`, `include_pulled`, and `rerank`. `page.total` reports the sample size, not the size of the filtered corpus.

```python
page = await client.works.sample(sample_size=5, seed=42)
print(page.total, [work.id for work in page.results])
```

```text
5 ['https://openalex.org/W2085380448', 'https://openalex.org/W4399769788', 'https://openalex.org/W3195558551', 'https://openalex.org/W579928232', 'https://openalex.org/W2512328841']
```

## Group works by a field

`group_by()` returns `Page[GroupByBucket]`, one bucket per value of a field, up to 200 buckets per call. `group_by()` and its cursor-paged `iterate_group_by()` exist on every resource client. Multi-field group-by (`"type,publication_year"`) nests the deeper dimensions in `bucket.groups`.

```python
page = await client.works.group_by(field="type")
print(page.total, len(page.results))
for bucket in page.results[:3]:
    print(bucket.key, bucket.count)
```

```text
296088889 25
https://openalex.org/types/article 177797844
https://openalex.org/types/book-chapter 24482520
https://openalex.org/types/conference-paper 18216264
```

## Search one field only

A request can carry only one search parameter, so the `search.*` fields have their own entry point:

```python
page = await client.works.search_scoped(
    "CRISPR", scope="title_and_abstract", page_size=2
)
print(page.total, "|", page.results[0].title)
```

```text
124787 | The Heroes of CRISPR
```

Scopes are `title`, `title_and_abstract`, `title_abstract_keywords`, `exact` (wildcards and proximity operators), and `semantic` (embedding search, at most 50 results and one request per second, with a restricted filter set). Free-text search costs more credits than a plain list request; the numbers are in [errors, retries, and rate limits](../upstream-quirks.md#errors-retries-and-rate-limits).

## Rebuild an abstract

OpenAlex stores abstracts as inverted indexes. `reconstruct_abstract()` (re-exported from `bibliofabric.openalex`) turns one back into text:

```python
from bibliofabric.openalex import reconstruct_abstract

text = reconstruct_abstract(work.abstract_inverted_index)
print(text[:80])
```

```text
Despite growing interest in Open Access (OA) to scholarly literature, there
```

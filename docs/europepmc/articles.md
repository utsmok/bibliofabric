---
title: "Europe PMC: Articles"
---

# Articles

`client.articles` covers article records: the `/search` endpoint, the per-article routes (full text, supplementary files, references, citations, database links, data links, labs links, status updates, community evaluations), and the `/fields` index terms. Every method sends `format=json` and returns typed models; paged methods return a `Page` whose records are `Article` models. The examples on this page use the client from the first block; later blocks reuse it.

```python
import asyncio

from bibliofabric.europepmc import EuropePmcClient

client = EuropePmcClient()
```

## Get one article

`get()` serves `GET /article/{source}/{id}`. Combined ids use the `SOURCE:ID` form: `MED:23903748` (PubMed), `PMC:PMC4221854` (PubMed Central), or `PPR:PPR324115` (preprints). A bare accession whose source the value carries (`PMC13810549`) also works, as do copied article URLs: Europe PMC article and abstract links (`https://europepmc.org/article/MED/23903748`), PubMed links (`https://pubmed.ncbi.nlm.nih.gov/23903748/`), and PubMed Central links (`https://pmc.ncbi.nlm.nih.gov/articles/PMC4221854/`). A bare PMID (`23903748`) carries no source, so `get()` rejects it with `ConfigurationError` that names the `client.articles.search(query="EXT_ID:...")` alternative.

```python
article = await client.articles.get("MED:23903748")
print(article.title, f"({article.pub_year})")
print("journal:", article.journal_info.journal.title)
print("cited by:", article.cited_by_count)
print("first author ORCID:", article.authors[0].author_id.value)
print("exists:", await client.articles.exists("MED:23903748"))
```

```text
Nanometre-scale thermometry in a living cell. (2013)
journal: Nature
cited by: 720
first author ORCID: 0000-0002-4189-3154
exists: True
```

`get()` requests `resultType=core`; pass `result_type="lite"` or `"idlist"` for lighter records. The API does not answer 404 for a miss: an id missing from the database answers HTTP 200 with an empty record, and `get()` raises `NotFoundError` for it. An unknown source code answers HTTP 200 with an error payload, and `get()` raises `ValidationError` for that. `exists()` sends a `GET` with `resultType=lite` and returns `False` for an unknown id; `HEAD` is not usable because the gateway answers it with 200 whether the article exists or not.

## Search

`search()` talks to the `/search` endpoint and returns one `Page[Article]`.

```python
page = await client.articles.search(
    query="CRISPR AND OPEN_ACCESS:Y", result_type="lite", page_size=5
)
print("total:", page.total)
print("next_cursor set:", page.next_cursor is not None)
print(page.results[0].title)
```

```text
total: 169433
next_cursor set: True
Controlling CRISPR: a review of current anti-CRISPR technologies.
```

`query` is a Europe PMC query string: free text, field queries (`DOI:`, `PMCID:`, `AUTH:`, `SRC:PMC`), boolean operators, and parentheses. The [search guide](../guide/search.md) covers the shared `select=` and paging parameters.

### Choose the record shape

`result_type` picks how much each record carries: `"idlist"` returns ids only, `"lite"` returns scalar metadata, and `"core"` (the default) adds the abstract, MeSH headings, grants, chemicals, and full text URLs.

```python
page = await client.articles.search(
    query="nanodiamond AND OPEN_ACCESS:Y", result_type="idlist", page_size=3
)
for record in page.results:
    print(record.id, record.source)
```

```text
42769596 MED
42921275 MED
42883136 MED
```

The route answers an invalid `resultType` with HTTP 200 and an XML `errorBean` body, and the client raises that answer as `APIError`. The synonym flag expands query terms with MeSH synonyms, for example `search(query="cancer", synonym=True)`.

### Sort results

`sort` takes an expression such as `"CITED desc"`, `"P_PDATE_D asc"`, or a sequence such as `["CITED", "desc"]`, which the client joins with a space. The field must be one of `CITED`, `P_PDATE_D`, `PDATE`, `AUTHOR_ID`, or `RELEVANCE`; other fields are rejected before the request.

```python
page = await client.articles.search(
    query="nanodiamond", sort="CITED desc", result_type="lite", page_size=3
)
for record in page.results:
    print(record.cited_by_count, record.title)
```

```text
1670 The antimicrobial activity of nanoparticles: present situati
1080 Ultrasensitive proteome analysis using paramagnetic bead tec
1037 Chemistry of MRI Contrast Agents: Current Challenges and New
```

Titles in this output are cut at 60 characters for brevity.

### Page through every match

Search pages with `cursorMark` tokens. `nextCursorMark` repeats unchanged once the result list is exhausted, and `iterate()` stops on that. `limit` bounds the number of records.

```python
count = 0
async for record in client.articles.iterate(
    query="nanodiamond AND SRC:MED", result_type="lite", page_size=5, limit=10
):
    count += 1
    print(record.id, record.title)
print("iterated:", count)
```

```text
42769596 Graphene-nanodiamond membranes for atomic-impact sensing: de
42921275 Spin-Uniform Nanodiamond Quantum Sensors for Reproducible In
42883136 Imaging Contrast of Diamond Nanoparticle Structures on Diffe
iterated: 10
```

Titles in this output are cut at 60 characters for brevity.

Pass a saved cursor back with `iterate(query="cancer", cursor=saved_cursor)` to resume. A search can take about ten seconds, and the client timeout default of 30 seconds covers that. `page_size` is capped at 1000, the maximum the API accepts; a larger value answers HTTP 404.

### Count matches

`count()` sends the same query and returns `hitCount` without fetching records.

```python
total = await client.articles.count(query="SRC:PPR AND TITLE:nanodiamond")
print("count:", total)
```

```text
count: 23
```

### Search over POST

`POST /searchPOST` is the same search with the parameters in a form-encoded body. `search_post()` mirrors `search()`, and cursor paging works on the route, so `iterate_post()` mirrors `iterate()` with the same `limit`, `cursor`, `on_error`, `on_page`, and `failures` parameters. `limit=0` sends no request, and a negative `limit` raises `ConfigurationError`.

```python
page = await client.articles.search_post(
    query="quantum dot", result_type="lite", page_size=2
)
print("post total:", page.total)

count = 0
async for record in client.articles.iterate_post(
    query="quantum dot", result_type="lite", page_size=5, limit=4
):
    count += 1
print("iterate_post records:", count)
```

```text
post total: 48370
iterate_post records: 4
```

### List the searchable fields

`index_terms()` returns the `/fields` terms; `client.profiles.fields()` returns the same list as a typed `FieldsResponse` model.

```python
terms = await client.articles.index_terms()
print(len(terms), terms[:5])
```

```text
143 ['ABBR', 'ABSTRACT', 'ACCESSION_ID', 'ACCESSION_TYPE', 'ACK_FUND']
```

## Fetch full text and supplementary files

The XML routes take a bare id (`PMC13810549`) or a combined id (`MED:23903748`).

```python
document = await client.articles.full_text_xml("PMC13810549")
print("JATS chars:", len(document.xml))

book = await client.articles.book_xml("NBK32884")
print("book chars:", len(book.xml))
```

```text
JATS chars: 174929
book chars: 23511
```

`full_text_xml()` and `book_xml()` return an `XmlDocument` around the answer
text. For a JATS article, `full_text()` reads that text into typed models,
so the authors, the affiliations, the references, the funding and the
declared files arrive as fields instead of markup (see
[JATS full text](../bibliofabric/jats.md)):

```python
article = await client.articles.full_text("PMC1817752")
print(article.doi, article.year, len(article.authors), len(article.references))
```

```text
10.1371/journal.pone.0000308 2007 3 37
```

Only open access articles have full text. A miss answers HTTP 404, or HTTP
200 with a small `fullTextXMLBean` wrapper document. The client raises
`NotFoundError` for the 404, and `WithheldError`, a subclass of
`NotFoundError`, when the wrapper says `isOpenAccess="N"`: the record
exists and Europe PMC withholds it. A `<message>` element inside a real
JATS document is content and never triggers either error. The XML routes
need `Accept: application/xml`, which the client sends per request.

`supplementary_files()` returns the supplementary files of an article as
one ZIP archive. The bundle holds the declared files only; pass
`include_inline_image=True` to add the article's inline images. The client
sends `Accept: application/zip`, because the route answers HTTP 406 to
`application/octet-stream` (see [upstream quirks](upstream-quirks.md)).
The route builds the archive on request and answers slowly, so the method
uses a timeout of at least 180 seconds whatever the client's setting:

```python
import io
import zipfile

bundle = await client.articles.supplementary_files("PMC1817752")
print(len(bundle), bundle[:2])
with zipfile.ZipFile(io.BytesIO(bundle)) as archive:
    print(archive.namelist())
```

```text
33961 b'PK'
['pone.0000308.s004.xls', 'pone.0000308.s002.doc', 'pone.0000308.s001.doc', 'pone.0000308.s003.txt']
```

## List references and citations

Both routes page with `page` and `pageSize` and return `Citation` records. `total` is the number of references or citations of the article.

```python
references = await client.articles.references("MED:23903748", page_size=5)
print("references total:", references.total)
print("first ref:", references.results[0].title)

citations = await client.articles.citations("MED:23903748", page_size=5)
print("citations total:", citations.total)
for record in citations.results[:3]:
    print("cited by:", f"{record.source}:{record.id}", record.title)
```

```text
references total: 22
first ref: Quantum dot nano thermometers reveal heterogeneous local thermogenesis in living cells.
citations total: 713
cited by: MED:42955633 Cell Labeling with Fluorescent Nanodiamonds for Visualization and Manipulation.
cited by: MED:42926025 The evolving role of diamond materials in neuroscience and neuroengineering.
cited by: MED:42695354 Optical multi-physical field imaging within single cells.
```

## Read the links of an article

`database_links()` returns the curated cross-references as paged `DatabaseLink` records. `data_links()` returns one envelope of categories (Altmetric, BioStudies, and others); `category=` and `obtained_by=` narrow it. `labs_links()` returns per-provider link counts.

```python
db_links = await client.articles.database_links("MED:23903748", page_size=5)
print("database_links total:", db_links.total)

data_links = await client.articles.data_links("MED:23903748")
category = data_links.data_link_list.category[0]
print("category:", category.name, category.category_link_count)

labs = await client.articles.labs_links("MED:23903748")
for provider in labs.links_count_list.provider[:2]:
    print("labs provider:", provider.provider_name, provider.links_count)
```

```text
database_links total: None
category: Altmetric 1
labs provider: BioStudies: supplemental material and supporting data 1
labs provider: Altmetric 1
```

`database_links` has no `total`: the route reports no hit count.

## Track status updates

`status_updates()` is the article status monitor (`POST /status-update-search`). It reports the status changes Europe PMC recorded for the queried articles, for example preprints that received a published version. Bare external ids need `source=`; combined ids carry their source.

```python
response = await client.articles.status_updates(["PPR:PPR324115", "MED:23903748"])
print("queried:", response.metrics.articles_queried)
print("with update:", response.metrics.articles_with_status_update)
for article in response.articles_with_status_update or []:
    print("update:", article.ext_id, article.status_updates)
```

```text
queried: 2
with update: 1
update: PPR324115 ['PUBLISHED_VERSION_AVAILABLE']
```

Articles without updates are counted in `metrics` and do not appear in the answer list, so an empty list is a normal answer. Recent journal articles and most preprints carry no updates.

## Read community evaluations

`evaluations()` returns the peer reviews an article received.

```python
response = await client.articles.evaluations("MED:23903748")
print("evaluations:", response.evaluation_list.evaluation)
```

```text
evaluations: []
```

Most articles carry no evaluations, so an empty list is the common answer.

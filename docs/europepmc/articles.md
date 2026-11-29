# Articles

`client.articles` covers the article record and its sibling routes: full text, supplementary files, references, citations, database links, data links, labs links, status updates, and community evaluations. The examples on this page use the client from the first block; later blocks reuse it.

```python
import asyncio

from bibliofabric.europepmc import EuropePmcClient

client = EuropePmcClient()
```

## Get one article

Combined ids use the `SOURCE:ID` form: `MED:23903748` (PubMed), `PMC:PMC4221854` (PubMed Central), or `PPR:PPR324115` (preprints). A bare accession whose source the value carries (`PMC13810549`) also works, as do copied article URLs: Europe PMC article and abstract links (`https://europepmc.org/article/MED/23903748`), PubMed links (`https://pubmed.ncbi.nlm.nih.gov/23903748/`), and PubMed Central links (`https://pmc.ncbi.nlm.nih.gov/articles/PMC4221854/`). A bare PMID (`23903748`) carries no source, so `get()` rejects it with `ConfigurationError` that names the `client.search.search(query="EXT_ID:...")` alternative. The `/article` path serves no query route, so `search()`, `iterate()`, `collect()`, `first()`, `count()`, and `batch_get()` raise `ConfigurationError`; searching belongs to `client.search`, and there is no route that returns many articles at once.

```python
article = await client.articles.get("MED:23903748")
print(article.title, f"({article.pub_year})")
print("journal:", article.journal_info.journal.title)
print("cited by:", article.cited_by_count)
print("first author ORCID:", article.author_list.author[0].author_id.value)
print("exists:", await client.articles.exists("MED:23903748"))
```

```text
Nanometre-scale thermometry in a living cell. (2013)
journal: Nature
cited by: 720
first author ORCID: 0000-0002-4189-3154
exists: True
```

`get()` requests `resultType=core`. A miss behaves in two ways: an unknown source code or an id missing from the database answers HTTP 200 with an error payload or an empty record, and the client raises `ValidationError` for both. `exists()` sends `GET` and returns `False` when the answer is a `NotFoundError`; `HEAD` is not usable because the gateway answers it with 200 whether the article exists or not (checked 2026-11-29).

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

Both methods return an `XmlDocument` around the answer text; typed JATS parsing is out of scope. Only open access articles have full text. A miss answers HTTP 404, or HTTP 200 with a small `fullTextXMLBean` wrapper document, and the client raises `NotFoundError` for either answer. A `<message>` element inside a real JATS document is content and never triggers that error. The XML routes need `Accept: application/xml`, which the client sends per request.

`supplementary_files()` returns the ZIP bundle of an article as bytes, with
`include_inline_image=True` to add the article's inline images. The client
sends `Accept: application/zip`, because the route answers HTTP 406 to
`application/octet-stream` (see [upstream quirks](upstream-quirks.md)):

```python
import io
import zipfile

bundle = await client.articles.supplementary_files("PMC13810549")
print(len(bundle), bundle[:2])
with zipfile.ZipFile(io.BytesIO(bundle)) as archive:
    print(archive.namelist()[:3])
```

```text
1623234 b'PK'
['ao6c09421_0005.gif', 'ao6c09421_0004.gif', 'ao6c09421_0010.webp']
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

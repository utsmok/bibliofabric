---
title: "Europe PMC: Annotations"
---

# Annotations

`client.annotations` talks to the annotations API at `https://www.ebi.ac.uk/europepmc/annotations_api`, a separate service from the REST web services. It serves text-mined annotations, named entities recognized in article sections and linked to ontology terms. The examples on this page use the client from the first block; later blocks reuse it.

```python
import asyncio

from bibliofabric.europepmc import EuropePmcClient

client = EuropePmcClient()
```

## Get the annotations of articles

```python
records = await client.annotations.by_article_ids(
    ["MED:23903748", "PMC:PMC4221854"], annotation_type="Chemicals"
)
print("records:", len(records))
annotation = records[0].annotations[0]
print(annotation.exact, [tag.name for tag in annotation.tags])
```

```text
records: 1
nitrogen ['nitrogen']
```

`by_article_ids()` takes one article id or a list (comma-joined into the `articleIds` parameter) and returns one `ArticleAnnotations` record per article. The optional filters are `annotation_type` (an annotation type such as `Chemicals`, `Diseases`, or `Taxonomy`), `annotation_sub_type`, `section` (a JATS section such as `Methods`), and `provider`. An article that exists in Europe PMC but carries no annotations of that type is absent from the answer list, as `PMC:PMC4221854` is above.

## Find articles annotated with an entity

The routes that start from an entity, a provider, or a relationship page with float cursor marks and return a `Page[ArticleAnnotations]`. `next_cursor` is the cursor to pass back as `cursor=` (the API's float cursor, stringified), or `None` once the API reports exhaustion.

```python
page = await client.annotations.by_entity("aspirin", page_size=5)
print("articles on page:", len(page.results))
print("next_cursor:", page.next_cursor)
print("first:", page.results[0].pmcid, page.results[0].annotations[0].exact)
```

```text
articles on page: 5
next_cursor: 182.731159806
first: PMC6895806 aspirin
```

Pass `cursor=page.next_cursor` to the next call to walk the pages:

```python
page = await client.annotations.by_entity(
    "aspirin", cursor=page.next_cursor, page_size=5
)
print("articles on page:", len(page.results))
```

```text
articles on page: 5
```

## Filter by provider, relationship, or section

```python
provider_page = await client.annotations.by_provider("Europe PMC", page_size=2)
print("by_provider:", len(provider_page.results))

related = await client.annotations.by_relationship("aspirin", "heart", page_size=2)
print("by_relationship:", len(related.results))

section_page = await client.annotations.by_section(
    annotation_type="Diseases", section="Methods", page_size=2
)
print("by_section:", len(section_page.results))
```

```text
by_provider: 2
by_relationship: 0
by_section: 2
```

`by_provider()` takes a provider name such as `Europe PMC`, `OpenTargets`, or `HES-SO_SIB`; an unknown name answers HTTP 400. `by_section()` covers the whole annotation store when called without a filter, so it requires at least `annotation_type`, `annotation_sub_type`, or `section` and raises `ConfigurationError` otherwise.

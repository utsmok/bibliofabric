---
title: "Zenodo: Vocabularies"
---

# Vocabularies

`client.vocabularies` reads Zenodo's reference lists. A vocabulary is a named list of allowed values (`resourcetypes`, `licenses`, `languages`, `communitytypes`), and each entry is a `ZenodoVocabulary`. Later blocks on this page reuse the `client` created here.

```python
import asyncio

from bibliofabric.zenodo import ZenodoClient

client = ZenodoClient()
```

Four large vocabularies (`funders`, `awards`, `affiliations`, `subjects`) live on their own top-level routes, and the client sends these names there automatically. Unknown names answer 404.

## Search one vocabulary

`search()` fetches one page of entries. Entries page like a search (`page` from 1, `page_size` up to 25 without a token) and the repository sorts them by title. `query` becomes the `q` parameter:

```python
page = await client.vocabularies.search("resourcetypes", page_size=10)
print(page.total, [entry.id for entry in page.results])

page = await client.vocabularies.search("licenses", query="creative")
print(page.results[0].english_title)
```

```text
43 ['publication-annotationcollection', 'publication-book', 'publication-section', 'software-computationalnotebook', 'publication-conferencepaper', 'publication-conferenceproceeding', 'publication-datapaper', 'dataset', 'image-diagram', 'image-drawing']
Creative Commons Attribution 1.0 Generic
```

`english_title` is the `en` title, or the first title the entry carries. A page whose offset crosses the search window of 10,000 entries raises `ConfigurationError` before anything is sent.

## Iterate every entry

`iterate(name)` walks the pages until the repository reports the end of the list. `limit` stops early; `limit=0` yields nothing without a request, and a negative limit raises before any request:

```python
types = [
    entry.english_title async for entry in client.vocabularies.iterate("communitytypes")
]
print(types)
```

```text
['Event', 'Organization', 'Project', 'Topic']
```

## Get one entry

`get(name, id)` fetches a single entry by its id; an unknown id raises `NotFoundError`:

```python
entry = await client.vocabularies.get("resourcetypes", "publication")
print(entry.revision_id, entry.props)
```

```text
1 {'csl': 'report', 'type': 'publication', 'eurepo': 'info:eu-repo/semantics/other', 'subtype': '', 'schema.org': 'https://schema.org/CreativeWork', 'datacite_type': '', 'openaire_type': 'publication', 'datacite_general': 'Text', 'openaire_resourceType': '0017'}
```

`title` and `description` map language codes to texts, and `props` carries the vocabulary-specific extras (`schemaorg` for resource types, `od_lic` for licenses, `alpha_2` for languages).

## Where to go next

- [OAI-PMH](oai.md) for the whole-repository views.
- [Results](../../guide/results.md) for how the models keep unknown fields.
- [Upstream quirks](../upstream-quirks.md) for the vocabulary routes that answer nothing.

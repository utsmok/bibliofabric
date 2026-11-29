---
title: "OpenCitations: Meta API"
---

# Meta API

The Meta API v1 (`https://api.opencitations.net/meta/v1`) holds the bibliographic metadata of the documents in the OpenCitations Index. `client.meta` exposes one method per documented operation; the rows share the shape of `MetadataRecord`. Later blocks on this page reuse the `client` created here.

```python
from bibliofabric.opencitations import OpenCitationsClient

client = OpenCitationsClient()

records = await client.meta.metadata("doi:10.1038/nature12373")
record = records[0]
print(record.title, record.type, record.pub_date)
print(record.identifiers[:2])
print(record.authors[0])
print(record.venue, "|", record.publisher)
```

```text
Nanometre-scale Thermometry In A Living Cell journal article 2013-07-31
[ParsedIdentifier(scheme='doi', value='10.1038/nature12373'), ParsedIdentifier(scheme='openalex', value='W2159974629')]
Kucsko, Georg [orcid:0000-0002-4189-3154 omid:ra/065021087]
Nature [issn:0028-0836 issn:1465-7392 issn:1476-4679 issn:1476-4687 issn:1744-7933 omid:br/0626016512] | Springer Science And Business Media Llc [crossref:297 omid:ra/0610116006]
```

## Read several records in one request

`metadata(ids)` accepts one prefixed identifier or a list of them, and packs the list into one request with the `__` separator the API documents. One row comes back per entity found, and an unknown identifier contributes no row. The accepted schemes are `doi`, `issn`, `isbn`, `omid`, `openalex`, `pmid`, and `pmcid`, which is wider than the Index API:

```python
records = await client.meta.metadata(
    ["doi:10.1108/jd-12-2013-0166", "doi:10.1038/nature12373"]
)
print(len(records), [record.title for record in records])
```

```text
2 ['Nanometre-scale Thermometry In A Living Cell', 'Setting Our Bibliographic References Free: Towards Open Citation Data']
```

A single string is split only where every part is a `scheme:value` pair, so one identifier whose value carries `__` stays whole. Missing values are empty strings, and the `identifiers`, `authors`, and `editors` properties parse the packed strings into `ParsedIdentifier` entries and plain person strings.

## Find what a person authored or edited

`by_author(id)` returns the entities the person authored, and `by_editor(id)` the entities they edited. The identifier is an ORCID (`orcid:0000-0002-8420-0696`; a bare iD gains the prefix) or the OpenCitations id of a responsible entity (`omid:ra/0601`):

```python
works = await client.meta.by_author("orcid:0000-0002-8420-0696")
print(len(works))
for record in works[:3]:
    print(record.pub_date, record.title)
```

```text
17
2025-07-30 Representing Provenance And Track Changes Of Cultural Heritage Metadata In RDF: A Survey Of Existing Approaches
2025 A Reproducible Workflow For The Creation Of Digital Twins In The Cultural Heritage Domain
2021-06-09 Classes Of Errors In DOI Names (Data Management Plan)
```

A person who edited nothing in Meta answers with an empty list; `by_editor()` returns `[]` for the ORCID above.

## Shape the rows

All three methods accept the same `require`, `filters`, `sort`, and `output_format` parameters as the Index API; the parameters are covered in [Index API](index-api.md#shape-the-rows). `output_format="csv"` parses into `MetadataRecord` rows like the JSON form.

## Query the SPARQL endpoint

The Meta dataset has a SPARQL endpoint at `https://sparql.opencitations.net/meta`. `client.meta.sparql()` and `client.meta.sparql_text()` take the same arguments as their Index counterparts:

```python
result = await client.meta.sparql(
    "SELECT ?br ?title WHERE { "
    "?br <http://purl.org/dc/terms/title> ?title ; "
    "<http://prismstandard.org/namespaces/basic/2.0/publicationDate> ?date "
    "} LIMIT 3",
    method="POST",
)
for row in result.rows():
    print(row["br"])
```

```text
https://w3id.org/oc/meta/br/0601
https://w3id.org/oc/meta/br/06010
https://w3id.org/oc/meta/br/060100
```

## Where to go next

- [Index API](index-api.md) for citations, references, and counts.
- [Upstream quirks](upstream-quirks.md) for the multi-id separator and the empty answers.

---
title: "iCite publications"
---

# Publications

The `pubs` resource reads one iCite route, `/pubs`, in two shapes: one
record per PMID in the path, and one batch per request in the `pmids`
parameter. Both answer `{"data": [record, ...]}` and validate into
`Publication`.

## One record

`get()` accepts a bare PMID or the `pubmed.ncbi.nlm.nih.gov` URL form and
normalizes both to the bare number. A PMID that iCite does not know
answers 200 with `{"data": []}`; the client raises `NotFoundError`.

```python
publication = await client.pubs.get("https://pubmed.ncbi.nlm.nih.gov/22897185/")
publication.relative_citation_ratio  # 1.4183...
publication.cited_by  # PMIDs of the citing papers
publication.citedByPmidsByYear  # [{"34032572": 2021}, ...]
```

## Many records

`batch_get_by_pmid()` splits its ids into chunks of 300, sends the chunks
concurrently, and returns a dict keyed by bare PMID. Ids deduplicate, and
ids iCite does not know are absent from the result; the example script
prints `fetched 2 of 3 requested` for that case. Records that fail
validation raise `ValidationError`, or land in the `failures` list with
`on_error="skip"`.

```python
result = await client.pubs.batch_get_by_pmid(
    ["22897185", "40000092", "40000023"], batch_size=2
)
result["22897185"].nih_percentile
```

`exists()` sends one GET and reads the record list, not the status code,
because the route answers 200 for unknown PMIDs.

## Metrics

The numeric fields are the iCite outputs: `relative_citation_ratio`
(RCR), `apt` (Approximate Potential to Translate), `nih_percentile`,
`citation_count`, `citations_per_year`, `expected_citations_per_year`,
`field_citation_rate`, and the topic proportions `animal`, `human`, and
`molecular_cellular`. A publication with no citations has `None` RCR and
`None` percentile. `x_coord` and `y_coord` place the record in the iCite
map, and `provisional` marks records whose citation data is not final.

## Export

`as_record()` turns a `Publication` into the shared `ExportRecord`, so the
core export writers accept iCite records:

```python
from bibliofabric.export import to_ris
from bibliofabric.icite import ICiteClient

async with ICiteClient() as client:
    result = await client.pubs.batch_get_by_pmid(["22897185"])
print(to_ris(result.values()))
```

The mapping carries title, authors (family and given names when iCite
splits them), year, journal abbreviation, DOI, PMID, reference PMIDs, and
the citation count. iCite has no volume, issue, pages, abstract, or ORCID
ids, so those stay unset; the RCR, APT, and NIH percentile ride in
`ExportRecord.extra`.

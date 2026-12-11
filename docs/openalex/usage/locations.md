---
title: "OpenAlex: Locations"
---

# Locations

`client.locations` talks to the `/locations` endpoint and returns `LocationRecord` models. The endpoint holds one row per copy of a work at one source, which makes it useful for OA-copy hunting and repository-harvest audits. Later blocks reuse the `client` from the first block.

```python
from bibliofabric.openalex import OpenAlexClient

client = OpenAlexClient()
```

```python
page = await client.locations.search({"doi": "10.7717/peerj.4375"})
print(page.total, "|", page.results[0].source_name)
```

```text
1 | PeerJ
```

## Get one copy row

Single rows are addressed by namespaced ids: `doi:`, `pmh:`, `pmid:`, or `mag:`. The client keeps the namespace intact, and a bare DOI 404s on this endpoint. List and search requests cost one credit.

```python
record = await client.locations.get("doi:10.7717/peerj.4375")
print(record.id, "|", record.source_name)
```

```text
doi:10.7717/peerj.4375 | PeerJ
```

Each row carries `work_id`, `native_id` with `native_id_namespace`, `provenance`, `title`, `type`, `language`, `is_oa`, `pdf_url`, `landing_page_url`, a typed `urls` list (`url`, `content_type`), a typed `ids` list (`id`, `namespace`, `relationship`), and the flattened `source_id`, `source_name`, and `publisher`.

## PDF links for a work

For "give me the PDF links for this work", prefer `client.works.oa_pdf_urls()` ([works](works.md#get-pdf-links)). It fetches the work once, orders the copies best OA first, and does not pay for a locations query. Use the locations endpoint when you need every copy row with its provenance and source; the helper returns the PDF links only.

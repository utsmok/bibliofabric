---
title: "ISSN Portal: ISSN and ISSN-L records"
---

# ISSN and ISSN-L records

The Portal serves one JSON-LD node per record at
`https://portal.issn.org/resource/ISSN/{issn}` and
`https://portal.issn.org/resource/ISSN-L/{issn}`. The node arrives through content negotiation with the `Accept: application/ld+json` header, which the client sends on every request. Later blocks reuse the client from the first block.

```python
import asyncio

from bibliofabric.issn import IssnClient


client = IssnClient()


async def main() -> None:
    async with client:
        record = await client.records.get("0028-0836")
        print("title:", record.title)
        print("format:", record.format)
        print(
            "issn:",
            record.issn,
            "issn-l:",
            record.issn_l,
            "key title:",
            record.key_title,
        )


asyncio.run(main())
```

```text
title: Nature.
format: medium:Print
issn: 0028-0836 issn-l: 0028-0836 key title: Nature (London)
```

## Identifier forms

`get()`, `raw()`, and `exists()` accept any spelling the normalizer understands. The compact form `00280836`, the printed word form `ISSN 0028-0836`, and URL forms such as `https://portal.issn.org/resource/ISSN/0028-0836` normalize to `0028-0836`:

```python
from bibliofabric.issn import is_valid_issn, require_issn

print("compact:", require_issn("00280836"))
print("url:", require_issn("https://portal.issn.org/resource/ISSN/0028-0836#focus"))
print("valid:", is_valid_issn("0028-0836"), is_valid_issn("0028-0837"))
```

```text
compact: 0028-0836
url: 0028-0836
valid: True False
```

A value that fails the check digit raises `ConfigurationError` before a request leaves the process. A valid but unregistered ISSN raises `NotFoundError`; the Portal answers those with a 404 and a JSON error body. See [Identifiers](../guide/identifiers.md) for the shared normalizers.

## Record fields

`IssnRecord` models the fields the Portal publishes today. Every model allows extra keys, so new fields stay reachable as model extras, and `record.raw` holds the untouched node. A node the models cannot read, for example a body that is not a JSON-LD object, raises `ValidationError` with the request and response attached.

| Field | JSON key | Content |
|---|---|---|
| `issn`, `issn_l`, `key_title` | `identifiedBy` | Properties that read the `#ISSN`, `#ISSN-L` and `#KeyTitle` nodes |
| `format` | `format` | `medium:Print` or `medium:Online` |
| `type` | `type` | The `bf:Work`, `bf:Instance`, `schema:Periodical` set |
| `type_dct` | `typeDct` | The DCT form-of-material code, for example `formofmaterial:a` |
| `main_title`, `name`, `alternate_name`, `title_variants` | same keys | Title variants; `title_variants` (JSON key `title`) mixes id references and language-tagged title objects |
| `title` | (no JSON key) | The main title flattened to one plain string, or the key title when the record has no main title |
| `identified_by` | `identifiedBy` | The identifier nodes, including `hasCancelledISSN` lists |
| `is_part_of` | `isPartOf` | Cluster memberships with ISSN-L and ISSN-H links |
| `spatial` | `spatial` | Country URIs |
| `url` | `url` | Access URLs |
| `has_cancelled_issn_l`, `has_incorrect_issn` | `hasCancelledISSN-L`, `hasIncorrectISSN` | Related ISSN lists |
| `main_entity_of` | `mainEntityOf` | Record status, modification date, ISSN centre attribution, creation activity |

Cancelled records answer a much smaller node with `@context`, `id`, `identifiedBy`, and `mainEntityOf` only. The flat identifier node then carries `cancelledInFavorOf` and the status `idStatus:Cancelled`; the same model covers both shapes, and `record.issn` works for both.

```python
cancelled = await client.records.get("0302-2889")
print("cancelled:", cancelled.issn, cancelled.main_entity_of.status)
```

```text
cancelled: 0302-2889 recordStatus:Cancelled
```

## Raw node access

```python
node = await client.records.raw("0028-0836")
print("raw modified:", node["mainEntityOf"]["modified"])
```

```text
raw modified: 2026-10-27
```

`raw` returns the parsed JSON object as sent. Use it when the Portal publishes a field that the model does not carry yet.

## ISSN-L clusters

`client.issn_l` accepts the ISSN-L value itself or any ISSN of the cluster (the print or the online medium) and returns the cluster node. The Portal serves the route only under the ISSN-L value, so a member ISSN costs one extra request: the client reads the record, takes its `#ISSN-L` value, and retries. The `hasPart` array lists every medium that shares the ISSN-L, print and online alike, each with its `identifier` and `format`.

```python
cluster = await client.issn_l.get("1476-4687")  # the online medium of Nature
print("cluster issn-l:", cluster.issn_l)
for part in cluster.has_part:
    print("  part:", part.identifier, part.format)
```

```text
cluster issn-l: 0028-0836
  part: 1476-4687 medium:Online
  part: 0028-0836 medium:Print
```

## The ISSN-L table

The ISSN Centre publishes the whole ISSN to ISSN-L mapping as a zip at `/public/issnltables.zip` (about 27 MB zipped and 2.6 million ISSNs on 2026-11-28). `client.issn_l.download_table()` streams it to a file and writes a temporary file next to the destination first, so that an interrupted download leaves no partial file in place. Two readers stream the members without unpacking the zip:

```python
from bibliofabric.issn import iter_issn_l_clusters, iter_issn_to_issn_l

path = await client.issn_l.download_table("/tmp/issnltables.zip")
print("downloaded:", path)

shown = 0
for link in iter_issn_to_issn_l(path):
    if link.issn in {"0028-0836", "1476-4687"}:
        print("link:", link.issn, link.issn_l, link.medium)
        shown += 1
    if shown == 2:
        break

for issn_l, issns in iter_issn_l_clusters(path):
    if issn_l == "0028-0836":
        print("cluster:", issn_l, sorted(issns))
        break
```

```text
downloaded: /tmp/issnltables.zip
link: 0028-0836 0028-0836 ta
link: 1476-4687 0028-0836 cr
cluster: 0028-0836 ['0028-0836', '1476-4687']
```

`iter_issn_to_issn_l()` yields one `IssnLink` per ISSN. Its `medium` comes from a third column that the readme of the zip does not mention; the values are the medium codes of MARC 21 field 007, positions 00 and 01 (`ta` printed text, `cr` online resource, `co` optical disc). `iter_issn_l_clusters()` yields each ISSN-L with every ISSN that links to it, the ISSN-L included. The table files carry a UTF-8 byte order mark; blank, whitespace-only, and one-column lines in the data are skipped.

## Existence checks

```python
print("exists:", await client.records.exists("0028-0836"))
print("exists:", await client.records.exists("9999-9994"))
```

```text
exists: True
exists: False
```

`client.records.exists(issn)` performs a `GET` and returns `False` on 404. Check-digit failures never reach the network; they raise `ConfigurationError`.

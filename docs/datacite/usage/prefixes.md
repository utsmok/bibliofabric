---
title: "DataCite: Prefixes"
---

# Prefixes

The `prefixes` resource lists the [DOI prefixes](https://support.datacite.org/reference/get_prefixes.md)
such as `10.5438` and the ledger of who holds them. A prefix record itself
carries almost nothing; its assignments point at the provider and clients
that use it. The snippets of this page run top to bottom with top-level
`await`, and the first block creates the `client` every later block
reuses.

## Get one prefix

```python
from bibliofabric.datacite import DataCiteClient

client = DataCiteClient()

prefix = await client.prefixes.get("10.5438")
print(prefix.prefix, "| created:", prefix.createdAt)
```

```text
10.5438 | created: 2011-03-30T08:56:21.000Z
```

The `prefix` field and the record id are the same string, and
`createdAt` is the only other attribute.

## Search prefixes

```python
from bibliofabric.datacite import PrefixFilters

page = await client.prefixes.search(PrefixFilters(state="unassigned"), page_size=5)
print(page.total, "unassigned prefixes")
```

```text
535 unassigned prefixes
```

`PrefixFilters` covers `state`, `client_id`, `provider_id`, and `year`.

## Read the DOIs of one prefix

`dois(id)` runs a `/dois` search filtered by `prefix`. Every `search()`
keyword argument forwards, including `filters=`.

```python
dois = await client.prefixes.dois("10.5438", page_size=3)
print(dois.total, "DOIs under 10.5438")
```

```text
450 DOIs under 10.5438
```

## Who holds a prefix

The ledger lives in two resources, `client.client_prefixes` and
`client.provider_prefixes`. Both carry only `createdAt` and `updatedAt`;
the prefix, the client, and the provider are relationships. See the
[clients](clients.md#prefix-assignments) and
[providers](providers.md#prefix-assignments) pages for worked examples.

## Production statistics

`totals()` reads `/prefixes/totals` with a required `client_id`: one
unpaged entry per prefix the client holds, with the same `count`,
`temporal`, and `states` fields as the client and provider totals. Pass a
list of client ids to cover several. Without a client id the route
answers `204 No Content`, so the method rejects a blank value before
sending a request.

```python
totals = await client.prefixes.totals("datacite.datacite")
print([(entry.id, entry.count) for entry in totals])
```

```text
[('10.14454', 75), ('10.5438', 35), ('10.25830', 1)]
```

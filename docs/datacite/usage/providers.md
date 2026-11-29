---
title: "DataCite: Providers"
---

# Providers

The `providers` resource reads the [DataCite members and consortium
organizations](https://support.datacite.org/reference/get_providers.md)
that manage clients and prefixes. Ids are lowercase symbols such as
`datacite` or `cern`. The snippets of this page run top to bottom with
top-level `await`, and the first block creates the `client` every later
block reuses.

## Get one provider

```python
from bibliofabric.datacite import DataCiteClient

client = DataCiteClient()

provider = await client.providers.get("datacite")
print(
    provider.symbol,
    "|",
    provider.displayName,
    "|",
    provider.memberType,
    "|",
    provider.region,
)
```

```text
DATACITE | DataCite | direct_member | EMEA
```

`memberType` distinguishes `direct_member`, `consortium`,
`consortium_organization`, `member_only`, and `developer` members, and
`rorId` carries the provider's ROR identifier when one exists.

## Search providers

```python
from bibliofabric.datacite import ProviderFilters

page = await client.providers.search(
    ProviderFilters(member_type="consortium", region="EMEA"),
    select=["symbol", "displayName"],
    page_size=5,
)
print(page.total, "EMEA consortia; first:", page.results[0].symbol)
```

```text
53 EMEA consortia; first: LUAY
```

`ProviderFilters` covers `member_type`, `region`, `organization_type`,
`focus_area`, `has_required_contacts`, `consortium_id`, and `year`.

## Read the DOIs of one provider

`dois(id)` runs a `/dois` search filtered by `provider-id`. Every
`search()` keyword argument forwards, including `filters=` for the
remaining `DoiFilters` fields.

```python
dois = await client.providers.dois("datacite", page_size=3)
print(dois.total, "DOIs under provider datacite")
```

```text
990 DOIs under provider datacite
```

`activities(id)` returns the account's provenance trail the same way
`clients.activities()` does, numbered paging only.

## Production statistics

`totals()` reads `/providers/totals`, one unpaged entry per provider. The
answer is not paged and covers every provider at once, around 1,600
entries today.

```python
totals = await client.providers.totals()
first = totals[0]
print(len(totals), "providers;", first.id, first.count)
print(
    "last year:", [(entry.title, entry.count) for entry in first.temporal["last_year"]]
)
```

```text
1633 providers; rpht 46241024
last year: [('2025', 19999598)]
```

## Prefix assignments

The provider side of the prefix ledger lives in `client.provider_prefixes`;
each record carries only timestamps, with the prefix and provider as
relationships.

```python
assignments = await client.provider_prefixes.search(page_size=5)
assignment = assignments.results[0]
print(
    assignment.relationships["prefix"].data.id,
    "held by provider",
    assignment.relationships["provider"].data.id,
)
```

```text
10.83353 held by provider nasasmd
```

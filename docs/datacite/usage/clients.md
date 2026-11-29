---
title: "DataCite: Clients"
---

# Clients

The `clients` resource reads the [repository and periodical accounts](https://support.datacite.org/reference/get_clients.md)
that register DOIs. Ids are lowercase symbols such as `datacite.datacite`
or `cern.zenodo`; the record's `symbol` field carries the same id
uppercase. The snippets of this page run top to bottom with top-level
`await`, and the first block creates the `client` every later block
reuses.

## Get one client

```python
from bibliofabric.datacite import DataCiteClient

client = DataCiteClient()

record = await client.clients.get("datacite.datacite")
print(record.symbol, "|", record.name, "|", record.clientType)
print("   domains:", record.domains, "| active:", record.isActive)
```

```text
DATACITE.DATACITE | DataCite | repository
   domains: ['*'] | active: True
```

`clientType` is `repository` or `periodical`, and the `issn` field holds
the print, electronic, and ISSNL values of periodical accounts.

## Search clients

```python
from bibliofabric.datacite import ClientFilters

page = await client.clients.search(
    ClientFilters(client_type="repository"),
    query="zenodo",
    select=["name", "symbol"],
    page_size=5,
)
print(page.total, "repository clients match 'zenodo'; first:", page.results[0].symbol)
```

```text
2 repository clients match 'zenodo'; first: DLR.DI-HTP
```

`ClientFilters` covers `client_type`, `provider_id`, `consortium_id`,
`certificate`, `software`, `repository_type`, and `year`, among others;
the model reference lists them all.

## Read the DOIs of one client

`dois(id)` runs a `/dois` search filtered by `client-id`, the same request
the `/clients/{id}/dois` route serves. Every `search()` keyword argument
forwards, so that you can add `query`, `sort`, `select`, and `filters=` on
top.

```python
dois = await client.clients.dois("cern.zenodo", page_size=3)
print(dois.total, "DOIs by cern.zenodo; first:", dois.results[0].doi)
```

```text
14226414 DOIs by cern.zenodo; first: 10.5281/zenodo.24648360
```

Zenodo registers new records constantly, so the total grows between runs.

## Read the activities of one client

`activities(id)` returns the provenance trail of the account: metadata
updates DataCite recorded for its DOIs. The page carries no cursor,
because the upstream next link leaves the account's own route, so walk
with `page=`.

```python
acts = await client.clients.activities("datacite.datacite", page_size=2)
print(
    acts.total,
    "activities; first:",
    acts.results[0].action,
    acts.results[0].prov_generated_at_time,
)
```

```text
13 activities; first: update 2021-07-08T10:02:17.193Z
```

Many clients have no recorded activities, and the call then returns an
empty page.

## Production statistics

`totals()` reads `/clients/totals`, one unpaged entry per client with the
client's DOI counts by state and year. Pass `provider_id` to cover only
that provider's clients; the full answer is large, so narrow it when you
can.

```python
totals = await client.clients.totals(provider_id="datacite")
print(len(totals), "clients with statistics")
first = totals[0]
print(first.id, first.count, [(state.title, state.count) for state in first.states])
```

```text
11 clients with statistics
datacite.blog 422 | states: [('Findable', 419), ('Registered', 3)]
```

## Prefix assignments

Each prefix assignment pairs one prefix with one client. The resource
itself only carries timestamps; the prefix and the account are
relationships. `provider_prefixes` holds the provider side the same way.

```python
assignments = await client.client_prefixes.search(page_size=5)
assignment = assignments.results[0]
print(
    assignment.relationships["prefix"].data.id,
    "held by client",
    assignment.relationships["client"].data.id,
)
```

```text
10.83353 held by client nasasmd.awards
```

---
title: "DataCite: Repositories"
---

# Repositories

The `repositories` resource is the [repository view](https://support.datacite.org/reference/get_repositories.md)
of the client accounts: an alias of `/clients` that serves every account,
periodicals included, so ids match `client.clients` ids. Its models carry
the re3data and OpenDOAR links that indexers need. The snippets of this
page run top to bottom with top-level `await`, and the first block
creates the `client` every later block reuses.

## Get one repository

```python
from bibliofabric.datacite import DataCiteClient

client = DataCiteClient()

repo = await client.repositories.get("cern.zenodo")
print(
    repo.symbol,
    "| re3data:",
    repo.re3data,
    "| opendoar:",
    repo.opendoar,
    "| software:",
    repo.software,
)
```

```text
CERN.ZENODO | re3data: https://doi.org/10.17616/R3QP53 | opendoar: None | software: Invenio
```

`re3data` and `opendoar` hold the registry links when the repository
registered them, and `certificate` lists certifications such as Core
Trust Seal.

## Search repositories

```python
from bibliofabric.datacite import RepositoryFilters

page = await client.repositories.search(
    RepositoryFilters(),
    query="arxiv",
    select=["symbol", "name", "re3data", "opendoar"],
    page_size=5,
)
print(page.total, "repositories match 'arxiv'; first:", page.results[0].symbol)
```

```text
1 repositories match 'arxiv'; first: ARXIV.CONTENT
```

`RepositoryFilters` extends `ClientFilters` with `consortium_id`, and both
accept `client_type`, `software`, `certificate`, `repository_type`, and
`year`. Filter values that select nothing are a common trap; drop the
filter and search by `query` alone when a combined call returns an empty
page.

## Read the DOIs of one repository

`dois(id)` runs a `/dois` search filtered by `client-id`. Every
`search()` keyword argument forwards, including `filters=`.

```python
dois = await client.repositories.dois("cern.zenodo", page_size=3)
print(dois.total, "DOIs via repositories.dois")
```

```text
14226414 DOIs via repositories.dois
```

For periodical accounts use `client.clients` instead, which serves every
account type; `repositories` is a convenience view, not a separate
registry.

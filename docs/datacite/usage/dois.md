---
title: "DataCite: DOIs"
---

# DOIs

The `dois` resource reads [DataCite DOI records](https://support.datacite.org/reference/get_dois.md).
Anonymous reads see `findable` records only; `registered` and `draft`
states need a login. This page shows the calls you will use most; the
[search guide](../../guide/search.md) explains `query`, `sort`, and
`select` in detail, and [paging](../../guide/paging.md) covers
`iterate()`, `collect()`, `first()`, and `count()`.

## Get a DOI

The snippets of this page run top to bottom with top-level `await`, so that
you can paste them into Jupyter or an async REPL, or wrap them in
`asyncio.run()`. The first block creates the client every later block
reuses.

`get()` accepts a bare DOI, a `doi:` prefix, and `https://doi.org/`
links, in any case, and normalizes them to the bare lowercase form. The
helpers `title`, `resource_type`, `client_id`, and `provider_id` read
the fields callers need most; usage counters such as `citationCount`
arrive with every record.

```python
from bibliofabric.datacite import DataCiteClient

client = DataCiteClient()

doi = await client.dois.get("10.5438/0012")
print(doi.doi, "|", doi.title)
print("   type:", doi.resource_type, "| year:", doi.publicationYear)
print("   client:", doi.client_id, "| provider:", doi.provider_id)
print("   cited:", doi.citationCount, "| state:", doi.state)

alias = await client.dois.get("https://doi.org/10.5438/0012")
print("via URL:", alias.doi)
```

```text
10.5438/0012 | DataCite Metadata Schema Documentation for the Publication and Citation of Research Data v4.0
   type: Text | year: 2016
   client: datacite.datacite | provider: datacite
   cited: 10 | state: findable
via URL: 10.5438/0012
```

An unknown DOI raises `NotFoundError`, and `exists()` answers `True` or
`False` with a single request.

```python
print(await client.dois.exists("10.5438/0012"))

try:
    await client.dois.get("10.9999/nope")
except Exception as error:
    print(type(error).__name__)
```

```text
True
NotFoundError
```

## Search with filters

`search()` takes a `DoiFilters` model or a plain mapping, a free-text
`query`, and paging arguments. List values in a filter join with commas,
which DataCite reads as OR; different keys AND. `page.meta` keeps the raw
envelope with its totals.

```python
from bibliofabric.datacite import DoiFilters

page = await client.dois.search(
    DoiFilters(client_id="cern.zenodo", resource_type_id="dataset"),
    query="photosynthesis",
    sort="-updated",
    select=["doi", "titles", "publicationYear"],
    page_size=5,
)
print(page.total, "total;", len(page.results), "on the page")
first = page.results[0]
print("first:", first.doi, first.publicationYear)
print("envelope meta:", page.meta["meta"])
```

DataCite silently ignores a `sort` value it does not know, so the client
rejects one before sending: `sort=` outside `DATACITE_SORT_OPTIONS` raises
`ConfigurationError`. The account and prefix routes accept their own set
(`DATACITE_ACCOUNT_SORT_OPTIONS`) and `/events` another
(`DATACITE_EVENT_SORT_OPTIONS`).

```text
1011 total; 5 on the page
first: 10.5281/zenodo.24636016 2026
envelope meta: {'total': 1011, 'totalPages': 203, 'page': 1}
```

DataCite silently ignores unknown query parameters, so a typo in a mapping
returns an unfiltered result instead of an error. The typed `DoiFilters`
fields are the safety net, because an unknown field name raises there.
Date filters such as `created` and `published` take years, not ISO
timestamps. Numbered paging reaches the first 10,000 records of a query;
beyond that the client raises `ConfigurationError` before sending a
request the API would answer with the wrong page.

## Page past the 10,000 record limit

`iterate()` and `collect()` walk the `page[cursor]` that DataCite serves
with no depth limit. A cursor walk always sorts by `created` ascending,
whatever `sort` says. `count()` returns the total with a one-record
request.

```python
seen = [
    record.doi async for record in client.dois.iterate({"prefix": "10.5438"}, limit=12)
]
print(len(seen), "records;", seen[0], "...", seen[-1])

records = await client.dois.collect({"prefix": "10.5438"}, limit=8)
print(len(records), "records collected")

total = await client.dois.count({"prefix": "10.5438"})
print(total, "records in the prefix")
```

```text
12 records; 10.5438/0001 ... 10.5438/0012
8 records collected
450 records in the prefix
```

## Read the activities of a DOI

`activities(doi)` returns the provenance trail of one DOI, newest first,
as `DataCiteActivity` records. The method pages the route itself and stops
at 10,000 records. The global `/activities` route sits on
`client.activities` with the usual search methods.

```python
activities = await client.dois.activities("10.5438/0012")
print(len(activities), "activities")
if activities:
    print(activities[0].action, activities[0].prov_generated_at_time)
```

```text
2 activities
update 2025-06-09T21:05:58.967Z
```

The `prov:*` attribute keys of the API are typed `prov_*` fields
(`prov_was_generated_by`, `prov_generated_at_time`, and friends); keys
DataCite adds land in `model_extra`.

## Ask for trimmed attributes

DataCite omits some attributes unless the request asks for them. Forward
the flags with `params=`. `detail=true` adds `xml`, the `*OverTime` series,
and relationship counts; `affiliation=true` and `publisher=true` add
identifier details that schema 4.3+ records carry.

```python
detailed = await client.dois.get("10.5438/0012", params={"detail": "true"})
print(
    "xml fetched:",
    detailed.xml is not None,
    "| monthly views:",
    len(detailed.viewsOverTime),
)

affiliations = await client.dois.get(
    "10.5438/0012", params={"affiliation": "true", "publisher": "true"}
)
print("creator:", affiliations.creators[0].name)
```

```text
xml fetched: True | monthly views: 0
creator: DataCite Metadata Working Group
```

This DOI has no affiliation identifiers, so the affiliation list stays
empty even with the flag set.

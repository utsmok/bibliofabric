---
title: "ROR: Data dumps"
---

# Data dumps

ROR publishes a dump of the whole registry with every release, in the `ror-data` community on Zenodo. Use a dump when you need every record, because the API reaches at most 10,000 records per query. The dump of 2026-11-19 (v2.16) holds 152,297 records in a 40.9 MB zip file.

```python
from bibliofabric.ror import RorClient

client = RorClient()
```

Later blocks reuse this `client`. In your own scripts, open it with
`async with RorClient() as client:` so that the HTTP session closes.

## List releases and download one

```python
dumps = await client.dumps.releases(limit=3)
for dump in dumps:
    print(dump.version, dump.publication_date, dump.doi)
```

```text
v2.16 2026-11-19 10.5281/zenodo.24378467
v2.15 2026-10-20 10.5281/zenodo.23500708
v2.14 2026-10-06 10.5281/zenodo.23187250
```

`releases()` reads the Zenodo search API with `all_versions=true`, so every ROR release is one `RorDump` record; without that parameter Zenodo collapses a release series into its newest version. The search orders by last update, not by publication date, so `releases()` is not the way to find the newest release. `latest()` reads the Zenodo concept record (6347574), which redirects to the newest release:

```python
latest = await client.dumps.latest()
print(latest.version, latest.doi, latest.publication_date)
print(latest.zip_file.key, latest.zip_file.size, "bytes")
```

```text
v2.16 10.5281/zenodo.24378467 2026-11-19
v2.16-2026-11-19-ror-data.zip 40861154 bytes
```

`download()` streams the zip to disk, creates missing parent directories, and returns the path. The zip lands in a temporary file next to the destination and replaces it only when complete, so an interrupted download leaves no partial file. A dump record also exposes `record_id`, `concept_id`, `doi`, `metadata`, `files`, and `links`.

The anonymous Zenodo search accepts 30 requests per minute, so the client paces its Zenodo requests to one every 2 seconds and pages the search by 25, the largest page for callers without a Zenodo account. `releases()` with a large `limit` takes a while.

## Read the records

```python
from bibliofabric.ror import iter_dump_records

path = await client.dumps.download(latest, "ror-data.zip")
records = 0
for org in iter_dump_records(path):
    if records == 0:
        print(org.id, org.display_name)
    records += 1
print(records, "records")
```

```text
https://ror.org/02d439m40 University Mental Health Research Institute
152297 records
```

`iter_dump_records()` reads the JSON member of the zip one record at a time (the `*_schema_v2.json` member when the zip holds several, as the ROR v1 zips do) and yields `Organization` models, the same models as `client.organizations.get()`. It never loads the whole file, and parsing the full dump takes seconds, not minutes. The function raises `ConfigurationError` when the zip has no `.json` member, when the member is not a JSON array, when a record lacks the comma before the next one, or when the member ends before the closing `]` of the array.

`iter_dump_records()` is a plain function, so the same call works with the sync client and without a client at all.

## Index records by external id

```python
from bibliofabric.ror import index_external_ids, iter_dump_records

fundref = index_external_ids(iter_dump_records(path), "fundref")
nsf = fundref["100000001"][0]
print(nsf.display_name, "|", nsf.id)
```

```text
U.S. National Science Foundation | https://ror.org/021nxhr62
```

`index_external_ids()` groups records by every `external_ids.all` value of one scheme. Keys drop whitespace, hyphens, and case, so an ISNI matches in the grouped (`0000 0004 0399 8953`), compact, and hyphenated spellings. The full dump yields about 30,000 FundRef ids, and `compact_external_id()` returns one id in that key form.

## Crosswalk to Crossref funder DOIs

Every Crossref Funder Registry DOI has the prefix `10.13039/` followed by the FundRef id, and both functions raise `ValueError` for input in any other form:

```python
from bibliofabric.ror import fundref_doi_from_id, fundref_id_from_doi

print(fundref_id_from_doi("https://doi.org/10.13039/100000001"))
print(fundref_doi_from_id("100000001"))
```

```text
100000001
10.13039/100000001
```

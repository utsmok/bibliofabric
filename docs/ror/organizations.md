---
title: "ROR: Organizations"
---

# Organizations

`client.organizations` queries `/organizations` and returns `Organization`
records. Pages hold 20 records and the API serves pages 1 to 500, so one
query reaches at most 10,000 records. A query that needs page 501 raises
`ConfigurationError` instead of returning part of the matches. To read the
whole registry, use a [data dump](dumps.md).

```python
from bibliofabric.ror import OrganizationFilters, RorClient

client = RorClient()
```

Later blocks reuse this `client`. In your own scripts, open it with
`async with RorClient() as client:` so that the HTTP session closes. The sync
twin `RorSyncClient` runs the same calls without `await`.

## Get one record

```python
org = await client.organizations.get("006hf6230")
print(org.id, "|", org.display_name, "|", org.types, "|", org.established)
```

```text
https://ror.org/006hf6230 | University of Twente | ['education', 'funder'] | 1961
```

The bare ROR id, the record URL (`https://ror.org/006hf6230`), and the form `ror.org/006hf6230` all work. `get()` returns records of every status, including inactive and withdrawn ones, and raises `NotFoundError` for an id that does not exist. `exists()` returns `False` for a missing record; it sends `GET`, because the ROR gateway answers `HEAD` with 403.

## The record model

| Field | Content |
|---|---|
| `id` | The record URL, such as `https://ror.org/006hf6230` |
| `names` | `Name` entries with `value`, `lang` (which may be `None`), and `types` (`ror_display`, `label`, `alias`, `acronym`) |
| `display_name` | The `ror_display` name, else the first `label`, else the first name |
| `types` | Any of `archive`, `company`, `education`, `facility`, `funder`, `government`, `healthcare`, `nonprofit`, `other` |
| `status` | `active`, `inactive`, or `withdrawn` |
| `established` | The year as an integer |
| `domains` | Website domains |
| `links` | `Link` entries of type `website` or `wikipedia`, with the URL in `value` |
| `locations` | `Location` entries with `geonames_id` and `geonames_details` (continent, country, subdivision, `lat`, `lng`, `name`) |
| `external_ids` | `ExternalId` entries with `type` (`grid`, `isni`, `wikidata`, `fundref`), `all`, and `preferred` |
| `relationships` | `Relationship` entries with `type` (`parent`, `child`, `related`, `successor`, `predecessor`), the other record's `id`, and a `label` |
| `admin` | `created` and `last_modified`, each with `date` and `schema_version` |

`external_ids_of_type("fundref")` returns every id of one scheme. Fields that ROR adds later are kept in `model_extra`.

## Search

```python
page = await client.organizations.search(query="university of twente")
print(page.total, "matches")
print(page.meta["types"][:2])
```

```text
37727 matches
[{'id': 'education', 'title': 'education', 'count': 18528}, {'id': 'funder', 'title': 'funder', 'count': 9054}]
```

`query` is a keyword search over names and external ids. It finds a FundRef id (`query=100000001`) and a Wikidata id (`query=Q1547084`, in upper case), but it does not find an ISNI (see [upstream quirks](upstream-quirks.md)). `Page.meta` carries ROR's facet counts (`types`, `countries`, `continents`, `statuses`).

`advanced` takes an Elasticsearch query string for the `query.advanced` parameter, for example `names.value:"University of Twente"` or `established:[1900 TO 2000]`. ROR rejects a request that carries both `query` and `advanced`; the client raises `ConfigurationError` with ROR's message. Only active records answer by default; pass `all_status=True` to include inactive and withdrawn records.

```python
page = await client.organizations.search(
    {"types": ["education", "nonprofit"], "country.country_code": "NL"},
    advanced="established:[1900 TO 2000]",
    all_status=True,
)
print(page.total, "matches")
```

```text
243 matches
```

ROR has no sort, field selection, cursor, or page-size parameters. Passing `sort=`, `select=`, `cursor=`, or `page_size=` raises `ConfigurationError` without a request, and so does passing `query` and `advanced` together: ROR rejects that combination.

## Filters

Filters travel in one `filter` parameter as `key:value` pairs. A list value repeats its key, which means OR, and different keys are joined with commas, which means AND. Pass a plain dict or the `OrganizationFilters` model; the model accepts the dot notation of the API (`country.country_code`) and the Python attribute name (`country_code`).

| Key | Matches |
|---|---|
| `status` | `active`, `inactive`, or `withdrawn` |
| `types` | One or more of the record types above |
| `country.country_code` | ISO 3166-1 alpha-2 code, any case |
| `country.country_name` | Country name in ROR's spelling |
| `locations.geonames_details.country_code` | Code of any location of the record |
| `locations.geonames_details.country_name` | Name of any location |
| `locations.geonames_details.continent_code` | Two-letter continent code |
| `locations.geonames_details.continent_name` | Continent name in ROR's spelling |

Any other key is a rejected request, and a value that contains a comma or a colon raises `ConfigurationError` client-side. Prefer the codes over the names, because a name must match the spelling of ROR exactly.

## Iterate and count

```python
n = await client.organizations.count({"country.country_code": "NL"})
print("NL organizations:", n)

async for org in client.organizations.iterate({"types": "funder"}, limit=3):
    print(org.id, org.display_name)
```

```text
NL organizations: 1920
https://ror.org/02fg4j559 Gimcheon University
https://ror.org/057p3dx48 Hanil University
https://ror.org/01wfzer83 Dire Dawa University
```

`iterate()` fetches page after page and stops at `limit`, at an empty page, or when `number_of_results` records were seen. `count()` returns `number_of_results`; ROR has no count-only route, so it fetches one page. `collect()` and `first()` accept the same arguments as `iterate()`.

ROR warns that a paged query without a filter can repeat or skip records between pages. For a complete list, narrow the query with a filter or read a [data dump](dumps.md).

## Affiliation matching

```python
matches = await client.organizations.match_affiliation("Univ. of Twente, Enschede, NL")
top = matches[0]
print(top.substring, "|", top.score, "|", top.chosen, "|", top.matching_type)
print(top.organization.display_name)
```

```text
Univ. of Twente, Enschede, NL | 1.0 | True | SINGLE SEARCH
University of Twente
```

`match_affiliation()` runs ROR's affiliation matcher (`?affiliation=`) and returns up to 10 `AffiliationMatch` candidates, each with the matched `substring`, a `score` from 0 to 1, a `matching_type`, and `chosen`, which is true for exactly one candidate. The full record is in `organization`.

## Identifier lookup and the funder crosswalk

```python
nsf = await client.organizations.by_funder_doi("10.13039/100000001")
print([o.display_name for o in nsf])

ut = await client.organizations.by_external_id("Q1547084", id_type="wikidata")
print([o.display_name for o in ut])
```

```text
['U.S. National Science Foundation']
['University of Twente']
```

`by_external_id()` searches `external_ids.all` through `query.advanced`, and ROR matches the stored spelling exactly, so it tries every spelling ROR may keep: an ISNI in its grouped, compact, and hyphenated form, and a Wikidata id in upper case. `id_type` restricts the result to one scheme (`fundref`, `grid`, `isni`, `wikidata`). The lookup includes inactive and withdrawn records, because a withdrawn record can still be the target of a crosswalk. ROR cannot search a value that contains a double quote, a backslash, or a colon, so pass the bare id; anything else raises `ConfigurationError`.

`by_funder_doi()` runs the same lookup for a Crossref Funder Registry DOI. `fundref_id_from_doi()` and `fundref_doi_from_id()` convert between the DOI and the bare FundRef id:

```python
from bibliofabric.ror import fundref_doi_from_id, fundref_id_from_doi

print(fundref_id_from_doi("https://doi.org/10.13039/100000001"))
print(fundref_doi_from_id("100000001"))
```

```text
100000001
10.13039/100000001
```

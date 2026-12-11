---
title: "OpenAIRE: Projects"
---

# Projects

`client.projects` queries `/v4/projects` and returns `Project` records. It supports the shared operations (`get`, `exists`, `search`, `iterate`, `collect`, `first`, `count`, `batch_get`) plus `facets`, and it is the only entity whose `sort` accepts dates.

```python
from bibliofabric.openaire import OpenAireClient, ProjectsFilters

client = OpenAireClient()
```

Later blocks reuse this `client`. In your own scripts, open it with
`async with OpenAireClient() as client:` so that the HTTP session closes.

```python
page = await client.projects.search(
    ProjectsFilters(funding_funder_shortname="EC"),
    query="quantum",
    page_size=3,
)
print(page.total, "EC projects match quantum")
for project in page.results:
    print(" ", project.id, "|", project.acronym or project.code, "|", project.title)
```

```text
1736 EC projects match quantum
  corda_______::fcd1382dfe330728ac344d2926d2c68a | QOM | Quantum Optomechanics: quantum foundations and quantum information on the micro- and nanoscale
  corda_____he::82baa45ebd1e54c0983be5ae3f1d0523 | QCOMPLEXITY | Quantum Complexity from Quantum Field Theories to Quantum Gravity.
  corda_____he::a4d55894818476b03fbeb92fa10feed5 | QNattyNet | Quantum-Native Communication Networks: from Quantum Message to Quantum Functioning
```

The `funder` filter matches the full grant id form and returns no rows for `EC`; `funding_funder_shortname` (wire name `funding.funder.shortname`) matches the short name, so use it for the European Commission. Filter fields live in `ProjectsFilters` (`funding_funder_shortname`, `funding_stream_id`, `country`, `start_year`, `organization_id`, and more); unknown fields pass through into the `filter` expression, so a filter the API adds later keeps working. The API renamed its filter and sort fields on 2026-12-09, and the model names follow its `<endpoint>?filter=help` lists.

## Sort projects

Projects sort by `relevance`, `start_date`, and `end_date`; anything else raises `ConfigurationError` before a request goes out:

```python
page = await client.projects.search(
    ProjectsFilters(start_year="2023"), sort="start_date:desc", page_size=3
)
for project in page.results:
    print(project.id, project.start_date, project.acronym or project.code)
```

```text
100010414___::0166da9337637fed67b3e47cdc10bf64 2023-01-01 SS-2023-102
100010414___::02cbee3da1bba1717db717869bcfe765 2023-01-01 SS-2023-147
100010414___::02f3125cd0aa77204ed8d7d361b67c6f 2023-01-01 EJPRD-2023-1
```

Rows whose dates tie keep whatever order the upstream returns, so equal
`start_date` rows are not stable across runs.

## Get one project

```python
project = await client.projects.get("corda_______::fcd1382dfe330728ac344d2926d2c68a")
print(
    project.acronym, "|", project.title, "|", project.start_date, "to", project.end_date
)
```

```text
QOM | Quantum Optomechanics: quantum foundations and quantum information on the micro- and nanoscale | 2009-11-01 to 2014-10-31
```

`get()` takes the internal id only; V4 has no by-id route, so the client reads `/v3/projects/{id}` and keeps the `::` colons unencoded. A missing id raises `NotFoundError`.

## Counts and aggregations

```python
n = await client.projects.count()
print("projects:", n)

by_status = await client.projects.facets("projectStatus")["projectStatus"]
print(by_status)
```

```text
projects: 3927154
{'completed': 3336562, 'ongoing': 363567, 'planned': 4856}
```

Facet totals come from a different aggregation path than a plain search, so treat them as a distribution (see [upstream quirks](../upstream-quirks.md)).

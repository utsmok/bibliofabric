---
title: "OSF Preprints"
---

# bibliofabric.osfpreprints

The OSF Preprints client (`bibliofabric.osfpreprints`) reads the preprint
corpus and the provider network of the Open Science Framework: preprint
records with files, citations, versions, contributors, and subjects, the
preprint providers with their licenses, citation styles, subjects, and
taxonomies, and the projects and components behind an OSF GUID with their
files. Every call returns typed Pydantic models, and an async client
ships with a generated sync twin that exposes the same methods.

The upstream reference is the [OSF APIv2 documentation](https://developer.osf.io/).

## Credentials

Public reads need no credentials. Pass an OSF personal token as `api_key`
(environment variable `OSFPREPRINTS_API_KEY`) to read private preprints and
provider moderation data; the token travels as `Authorization: Bearer`.
The token-backed routes wrapped here (`review_actions`, `moderators`,
`subscriptions`, `withdraw_requests`) answered 401 during development, so
their response shapes are modeled from the API description only. The API
documentation names the OSF terms of use
(`https://osf.io/terms_of_use/`) as the governing terms and states no data
license. The client paces itself at one request per second; the OSF API
publishes no rate-limit contract.

## Quick start

```python
import asyncio

from bibliofabric.osfpreprints import OsfPreprintsClient, PreprintFilters


async def main() -> None:
    async with OsfPreprintsClient() as client:
        record = await client.preprints.get("muryv_v2")
        print(record.title, "-", record.provider_id)
        print("doi:", record.doi, "| landing page:", record.html_url)

        page = await client.preprints.search(
            PreprintFilters(provider="psyarxiv"),
            sort="-date_published",
            page_size=25,
        )
        print(f"{page.total} PsyArXiv preprints")
        for record in page.results[:2]:
            print(" ", record.id, "-", record.title)

        citation = await client.preprints.styled_citation("muryv_v2", "apa")
        print(citation.citation)

        providers = await client.providers.collect()
        print(
            f"{len(providers)} providers, e.g.", providers[0].id, "-", providers[0].name
        )

        provider_page = await client.providers.preprints("osf", page_size=25)
        print(f"osf provider serves {provider_page.total} preprints")


asyncio.run(main())
```

```text
Free recall is sculpted by naturalistic event structure - psyarxiv
doi: 10.1017/S136672892610159X | landing page: https://osf.io/preprints/psyarxiv/muryv_v2/
67132 PsyArXiv preprints
  muryv_v2 - Free recall is sculpted by naturalistic event structure
  fmv6g_v1 - When I Create With Generative AI, Does It Still Feel Like Mine? Psychological Ownership in Human–AI Co-Creation: A Systematic Review and Meta-Analysis
Mavrou, I., Mavrou, S., & Kyriakou, A. (2026, November 29). Moral identity and language jointly influence how bilinguals feel and decide. https://doi.org/10.1017/S136672892610159X
32 providers, e.g. acctrt - Accounting Research & Thought
osf provider serves 78304 preprints
```

Totals move as new preprints arrive; the exact numbers above come from one
run. `search(page=)` walks numbered pages (up to 100 records per page), and
`iterate()` and `collect()` follow the `next` links the API serves page by
page.

## Sync quick start

`OsfPreprintsSyncClient` is generated from the async client and behaves the
same: same resources, parameters, errors, and rate limits. It never starts
or needs an event loop, so it works in scripts, Jupyter, and threads.

```python
from bibliofabric.osfpreprints import OsfPreprintsSyncClient

with OsfPreprintsSyncClient() as client:
    record = client.preprints.get("muryv_v2")
    print(record.title, record.doi)
```

## Projects and components

`client.projects` reads a project, which the OSF API calls a node, and
walks its files. `osf_guid()` reads the five-character GUID out of an
`osf.io` URL, out of a DOI under an OSF registrant (`10.17605/`,
`10.31219/`, `10.31234/`, `10.31235/`), or out of a bare id; every other
DOI raises `ConfigurationError`, because a DOI outside those registrants
never names an OSF resource.

```python
import asyncio

from bibliofabric.osfpreprints import OsfPreprintsClient


async def main() -> None:
    async with OsfPreprintsClient() as client:
        project = await client.projects.get("doi:10.17605/OSF.IO/EZCUJ")
        print(project.id, "-", project.title)

        files = await client.projects.files("https://osf.io/ezcuj/", max_nodes=6)
        print(f"{len(files)} files")
        for record in files:
            print(" ", record.materialized_path, "-", record.size, "bytes")


asyncio.run(main())
```

```text
ezcuj - Reproducibility Project: Psychology
9 files
  /OSC2012.pdf - 216945 bytes
  /ReplicationReport_incl_Methods_Correll2008_byLeBel_final.doc - 53248 bytes
  /Original Author Response/letter_to_the_editor.pdf - 79875 bytes
  ...
```

`get()` returns a `Project` with the attributes the node route serves
(`title`, `description`, `category`, `tags`, `custom_citation`,
`node_license`, ...) and the helpers `parent_id`, `root_id`, and
`html_url`. `files()` lists the `osfstorage` of the project first and then
of its child nodes in tree order, follows folders up to `max_depth` levels
(default 4), and leaves folder records out; each file carries its
`materialized_path`. `max_nodes` (default 200) bounds the walk: the
storage root of every visited node and every folder listing count against
it, so one call sends at most that many listing requests, plus their
pages and one child listing per node.

## What the client covers

- `client.projects`: the project and component node behind a GUID
  (`get()`), the `osfstorage` files of a project and its child nodes
  (`files()`), and the GUID helper `osf_guid()`.
- `client.preprints`: list and detail routes, plus the files, osfstorage
  file listing, citation, styled citation, contributors, identifiers,
  subjects, versions, institutions, and review actions of one preprint.
- `client.providers`: the provider list and detail routes, plus each
  provider's preprints, licenses, citation styles, subjects, highlighted
  subjects, taxonomies, highlighted taxonomies, moderators, subscriptions,
  and withdrawal requests.

The API carries no server-side full-text search; narrowing happens through
filters (see `PreprintFilters`). See [upstream quirks](upstream-quirks.md)
for the details that shape these calls.

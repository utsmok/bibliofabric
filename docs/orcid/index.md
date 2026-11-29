---
title: "ORCID"
---

# bibliofabric.orcid

The ORCID client (`bibliofabric.orcid`) reads public researcher profiles
from the [ORCID Public API v3.0](https://info.orcid.org/documentation/integration-guide/public-api/):
the record summary, the person section with its sub-sections, the
activities summary with its eleven sections and single items, and two
search routes over the registry index. Every call returns typed Pydantic
models, and an async client ships with a generated sync twin that exposes
the same methods.

The upstream references are the [Public API guide](https://info.orcid.org/documentation/integration-guide/public-api/)
and the [swagger document](https://pub.orcid.org/v3.0/) it links to.

## Credentials

Reads work without credentials. A token lifts the daily read quota from
25,000 per IP address to 100,000 per registered public API client. Give
the client one of two things through the environment (prefix `ORCID_`):

- `ORCID_ACCESS_TOKEN`: a token you already hold. The client sends it as
  a bearer header.
- `ORCID_CLIENT_ID` and `ORCID_CLIENT_SECRET`: the client mints a
  `/read-public` token at `https://orcid.org/oauth/token` on the first
  request, reuses it, and mints a new one after a 401. Setting only one
  of the pair raises `ConfigurationError`.

Each credential also takes a constructor shortcut: `OrcidClient(access_token="...")`, or `OrcidClient(client_id="...", client_secret="...")`; `mailto="you@example.org"` sets the contact address in the `User-Agent`. An explicit argument overrides the environment, and the token wins when a token and a credential pair are both given.

The client paces itself at 4 requests per second, inside the documented
12 requests per second for public callers. See
[settings](../guide/settings.md) for the shared knobs such as
`ORCID_TIMEOUT` and `ORCID_MAX_RETRIES`. The member API needs member
credentials and is not wrapped.

## Quick start

```python
import asyncio

from bibliofabric.orcid import OrcidClient


async def main() -> None:
    async with OrcidClient() as client:
        record = await client.records.get("https://orcid.org/0000-0002-1694-233X")
        name = record.person.name
        print(name.given_names.text, name.family_name.text)

        works = await client.activities.works("0000-0002-1694-233X")
        print(len(works.put_codes()), "works in the record")

        page = await client.records.expanded_search(
            query="family-name:Hickey", page_size=5
        )
        print(page.total, "people named Hickey")
        for result in page.results:
            print(" ", result.orcid_id, result.given_names, result.family_names)


asyncio.run(main())
```

`get()` accepted the URL form, and the bare iD worked for the calls after
it; both spellings normalize to `0000-0002-1694-233X`. Totals in the
output are live numbers and shift as ORCID registers new records.

```text
Thomas B. Hickey
51 works in the record
520 people named Hickey
  0000-0003-4544-3254 Delia Hickey
  0000-0001-8266-8597 Brice Hickey
  0000-0002-3030-4289 Richard Hickey
  0000-0001-9199-3316 Caoibhe Hickey
  0000-0001-7692-3061 Robert Hickey
```

## Sync quick start

`OrcidSyncClient` is generated from the async client and has the same
methods without `async` and `await`. It never touches an event loop, so it
also works inside a running loop, in Jupyter, and in threads; see
[When to use the sync client](../guide/async-sync.md).

```python
from bibliofabric.orcid import OrcidSyncClient

with OrcidSyncClient() as client:
    record = client.records.get("0000-0002-1694-233X")
    print("claimed:", record.history.claimed)

    work = client.activities.work("0000-0002-1694-233X", 145464015)
    print(work.title.text, "-", work.journal_title.text)

    found = client.records.first(query="Turing")
    print("first Turing match:", found.orcid_identifier.path)
```

```text
claimed: True
Parsing and Matching Dates in VIAF - Code4Lib Journal
first Turing match: 0000-0002-0185-5110
```

## What the client offers

ORCID binds every record route to one ORCID iD. `client.records` reads
the record summary and runs both search routes; `client.person` and
`client.activities` are record-bound, so they support `get()` and
`exists()` and raise `ConfigurationError` for the search operations. The
search entry points on `client.records` require a `query` and raise
`ConfigurationError` for a blank one. `batch_get()` is disabled on every
resource, because no ORCID route reads several iDs at once.

| Attribute | Returns | Adds |
|---|---|---|
| `client.records` | `OrcidRecord`, the record summary, and both search routes | `representation(orcid)` for XML, `csv()` for the CSV search |
| `client.person` | `Person` and its sub-sections | `personal_details()`, `biography()`, `emails()`, and five more readers |
| `client.activities` | `ActivitiesSummary` and its eleven sections | one reader per section, `work()`, `works_bulk()`, `funding()`, `peer_review()`, `education()`, `employment()`, `affiliation_item()`, `representation()` |

Every iD argument accepts the URL form, the compact 16-digit form, and
the hyphenated iD; the client normalizes them all.

## Examples

Runnable scripts live in
[packages/bibliofabric/examples/orcid](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/orcid):

- `quickstart.py` fetches a record, counts works, and searches the registry.
- `works_detail.py` walks the works section and fetches full works in bulk.
- `sync_quickstart.py` runs record, person, and search calls on `OrcidSyncClient`.

## Next

- [Records](usage/records.md), the record summary, its sections, and the XML representation.
- [Person](usage/person.md), the name, biography, keywords, and other sub-sections.
- [Activities](usage/activities.md), the section that holds works, fundings, and employments.
- [Search](usage/search.md), both routes and the Solr query syntax.

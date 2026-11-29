# DOI resolution

The DOI client (`bibliofabric.doi`) talks to the DOI System proxy at
[doi.org](https://www.doi.org). It looks up the registration agency of a DOI,
reads the Handle.net record behind it, resolves a DOI to its landing page,
lists the redirect targets, and fetches metadata through content negotiation
in the representations Crossref, DataCite, and mEDRA serve (CSL JSON,
DataCite JSON, schema.org JSON-LD, BibTeX, RIS, XML, and formatted
citations). Calls return typed Pydantic models, plain text, or bytes, and
every async method has a generated sync twin with the same API.

## Credentials

The proxy needs no credentials. doi.org publishes no rate limit, and the
client paces itself at 2 requests per second out of courtesy. Tunables such
as `DOI_TIMEOUT` and `DOI_MAX_RETRIES` are described in
[Settings](../guide/settings.md). Install bibliofabric as described in
[Setup](../guide/setup.md).

## Quick start

```python
import asyncio

from bibliofabric.doi import DoiClient


async def main() -> None:
    async with DoiClient() as client:
        for answer in await client.agencies(
            ["10.1038/nature12373", "10.5281/zenodo.1238808", "10.9999/nope"]
        ):
            print(answer.DOI, "->", answer.RA or answer.status)

        item = await client.csl("https://doi.org/10.1038/nature12373")
        print(item.title)

        print("landing page:", await client.landing_url("10.1038/nature12373"))


asyncio.run(main())
```

```text
10.1038/nature12373 -> Crossref
10.5281/zenodo.1238808 -> DataCite
10.9999/nope -> DOI does not exist
Nanometre-scale thermometry in a living cell
landing page: https://www.nature.com/articles/nature12373
```

The proxy answers HTTP 200 for every DOI, so an unregistered DOI carries a
`status` string instead of an agency name and nothing raises. `csl()`
negotiates the CSL JSON record of the DOI and parses it into a `CslItem`.
`landing_url()` reads the URL entry of the handle record without fetching
the landing page. A bare DOI, a `https://doi.org/` URL, and a `doi:` string
are all accepted; see [Identifiers](../guide/identifiers.md).

## Sync quick start

The generated twin `DoiSyncClient` has the same methods without `async` and
`await`, and works in plain scripts, in Jupyter, and inside a running event
loop. See [Async and sync clients](../guide/async-sync.md) for when to pick
which.

```python
from bibliofabric.doi import DoiSyncClient

with DoiSyncClient() as client:
    response = client.resolve("10.1038/nature12373")
    print(response.status_code, response.headers["location"])

    for location in client.locations("10.1038/nature12373"):
        print(location.mode, location.href)
```

```text
302 https://www.nature.com/articles/nature12373
legacy https://www.nature.com/articles/nature12373
None https://api.crossref.org/v1/works/10.1038%2Fnature12373/transform
```

`resolve()` returns the resolver's 302 answer, and `locations()` lists every
URL the proxy could redirect a DOI to.

## What the client offers

The proxy has a handful of small routes and no list or search route, so
`DoiClient` carries every method itself and there is no paging.

| Method | Returns | What it does |
|---|---|---|
| `agencies(dois)`, `agency(doi)` | `AgencyAnswer` | Registration agency lookup, one DOI or a batched list |
| `handle(doi, index=, type=, auth=, cert=)` | `HandleRecord` | The Handle.net record with its values |
| `landing_url(doi)` | `str` | The `URL` entry of the handle record |
| `resolve(doi)` | `httpx.Response` | The resolver's 302 for `text/html` |
| `locations(doi)` | `RedirectLocation` list | Every redirect target, from `?action=showurls` |
| `content(doi, media_type)` | `CslItem`, `DataciteRecord`, `SchemaOrgThing`, `str`, or `None` | Content negotiation with a typed answer for the three JSON media types |
| `csl(doi)`, `datacite(doi)`, `schema_org(doi)` | one typed model | Shortcuts for the parsed JSON representations |
| `text(doi, media_type)` | `str` | BibTeX, RIS, the XML dialects, and formatted citations |
| `raw(doi, media_type, follow_redirects=)` | `bytes` | The un-parsed bytes of the 302 or of the metadata |

Errors raise `NotFoundError`, `APIError`, or `ConfigurationError`; see
[Errors](../guide/errors.md). How the models parse dates, lists, and unknown
fields is covered in [Results](../guide/results.md).

## Examples

Runnable scripts live in
[packages/bibliofabric/examples/doi](https://github.com/utsmok/bibliofabric/tree/main/packages/bibliofabric/examples/doi):

- `quickstart.py`: agencies, CSL JSON, landing page.
- `sync_quickstart.py`: handle record, resolver redirect, redirect targets.
- `formats.py`: one Crossref DOI and one DataCite DOI in several metadata
  formats.

Scripts that chain several clients are described in
[Combining clients](../guide/combine.md).

## Next

- [Registration agencies](agencies.md): the `/ra/` lookup, single and
  batched.
- [Handles](handles.md): records, landing URLs, redirects, and redirect
  targets.
- [Metadata](metadata.md): content negotiation and the media type catalog.
- [Upstream quirks](upstream-quirks.md) and the [API
  reference](reference.md).

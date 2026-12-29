---
title: "Errors, retries, and rate limits"
---

# Errors, retries, and rate limits

Every client raises the same exception hierarchy. A failed call raises a
typed exception with the HTTP context attached, retries happen by default
for transient failures, and the client paces itself so you stay under each
API's limits. This page shows what you catch, what the library retries on
its own, and what you tune when an API has its own budget.

## What a failed call raises

A 404 raises `NotFoundError`, a 429 raises `RateLimitError` with the parsed
`Retry-After` in `.retry_after`, 401 and 403 raise `AuthError`, and any
other status of 400 or more raises `APIError`. Catching `BibliofabricError`
catches every error the library raises. The full hierarchy and its
attributes are in [Errors](../bibliofabric/errors.md).
A bot challenge page or an empty HTTP 202 from a WAF raises `BlockedError`,
and Europe PMC's wrapper for a withheld record raises `WithheldError`, a
`NotFoundError` subclass. Both mean that the record exists and the client
did not get it, so do not record either as a miss.

A network failure raises `NetworkError`, and a request that exceeded the
timeout raises `TimeoutError`. Passing unsupported search parameters raises
`ConfigurationError` before any request is sent.

Every exception carries the HTTP context: `.status_code`, `.request`, and
`.response` when a response exists. `AuthError` and `APIError` carry the
parsed JSON error body in `.body`, and their message includes a short,
sanitized summary of that body.

## Print what you caught

The example fetches a DOI that no OpenAlex record has and prints the fields
that matter when you debug.

```python
import asyncio

from bibliofabric import NotFoundError
from bibliofabric.openalex import OpenAlexClient


async def main() -> None:
    async with OpenAlexClient() as client:
        try:
            await client.works.get("10.9999/not-a-real-doi")
        except NotFoundError as error:
            print("type:", type(error).__name__)
            print("status_code:", error.status_code)
            print("message:", error.message)
            print("body:", error.body)


asyncio.run(main())
```

```text
type: NotFoundError
status_code: 404
message: API request failed with status 404
body: {'error': 'Not Found', 'message': 'Work doi:10.9999/not-a-real-doi not found'}
```

Credential query parameters stay out of exception text: the client scrubs
them before it builds the message, so a leaked log line cannot carry a key.

## Retries happen without your code

A `get()` call makes up to four attempts: the first try plus
`max_retries` retries, three by default. A failed attempt is retried when
the HTTP method is idempotent (`GET`, `HEAD`, `OPTIONS`, `PUT`, `DELETE`)
and one of these happened:

- the API answered 429, 500, 502, 503, or 504
- the connection failed (`NetworkError`)
- the request timed out (`TimeoutError`)

The wait between attempts honors a `Retry-After` header exactly, in
seconds or as an HTTP date, even above `max_retry_wait`. Without that
header the client uses jittered exponential backoff capped at
`max_retry_wait` (60 seconds). When the last
attempt still fails, the exception reaches your code, and `RateLimitError`
carries the last `Retry-After` value in `.retry_after`.

Pass `retry=False` to `client.request()` to disable retries for one call,
or `retry=True` to retry a non-idempotent call such as a read-only `POST`
batch request. For clients with OAuth tokens, a 401 triggers one automatic
token refresh and retry before `AuthError` is raised.

## Skip bad records during a harvest

By default, one record that fails validation stops the harvest with
`ValidationError`. Pass `on_error="skip"` and a list, and the search
methods (`search`, `iterate`, `collect`, `first`, `batch_get`) drop the bad
record and append the `ValidationError` to your list instead; the untouched
payload is on the exception as `.raw`.

```python
import asyncio

from bibliofabric.openalex import OpenAlexClient


async def main() -> None:
    async with OpenAlexClient() as client:
        failures = []
        works = await client.works.collect(
            {"publication_year": 2024, "is_oa": True},
            limit=10,
            on_error="skip",
            failures=failures,
        )
        print("collected:", len(works), "works")
        print("skipped:", len(failures), "records")


asyncio.run(main())
```

```text
collected: 10 works
skipped: 0 records
```

The list stayed empty because every record validated. Each `ValidationError`
in `failures` keeps the untouched payload in `.raw`, which is what you need
to report a model gap.

## Harvest an OAI-PMH repository

Clients that mount an OAI-PMH harvester (arXiv, Zenodo, DOAB, and OAPEN
expose it as `client.oai`) map the OAI `error` element of an answer onto the same
hierarchy: `idDoesNotExist` raises `NotFoundError`, a wrong argument
raises `ConfigurationError`, and a rejected resumption token raises
`BadResumptionTokenError`, which tells you to restart the harvest from
the first page. `iterate_pages` reports the harmless codes
(`noRecordsMatch`, `noSetHierarchy`) as a typed `OaiError` on the page
instead of raising, so an empty set needs no exception handling. The
details are in [The OAI-PMH harvester](../bibliofabric/oai.md).

## Client-side rate limits

The limiter in every client spaces requests and bounds how many run at once.
Three settings control it, and each client ships defaults that match what
its API tolerates:

| Client | Default pace (requests/s) | Default concurrency |
|---|---|---|
| [OpenAlex](../openalex/upstream-quirks.md) | 10 (semantic search 1) | 5 |
| [OpenAIRE](../openaire/upstream-quirks.md) | 2 (Scholix 1) | 4 |
| [Crossref](../crossref/upstream-quirks.md#exceptions) | 3 | 3 |
| [ROR](../ror/upstream-quirks.md) | 6 | 5 |
| [Zenodo](../zenodo/upstream-quirks.md) | 2 | 5 |
| [DataCite](../datacite/upstream-quirks.md) | 1.5 | 3 |
| [OpenCitations](../opencitations/upstream-quirks.md) | 3 | 3 |
| [DOI](../doi/upstream-quirks.md) | 2 | 2 |
| [Semantic Scholar](../semanticscholar/upstream-quirks.md) | 1 | 1 |
| [ORCID](../orcid/upstream-quirks.md) | 4 | 4 |
| [Europe PMC](../europepmc/upstream-quirks.md) | 3 | 2 |
| [Wikidata](../wikidata/upstream-quirks.md) | 2 | 1 |
| [DOAJ](../doaj/upstream-quirks.md) | 1 | 2 |
| [ISSN Portal](../issn/upstream-quirks.md) | 1 | 2 |
| [arXiv](../arxiv/upstream-quirks.md) | 1/3 | 1 |
| [bioRxiv and medRxiv](../rxiv/upstream-quirks.md) | 1 | 1 |
| [ClinicalTrials.gov](../clinicaltrials/upstream-quirks.md) | 0.5 | 2 |
| [INSPIRE-HEP](../inspirehep/upstream-quirks.md) | 2 | 2 |
| [HAL](../hal/upstream-quirks.md) | 3 | 2 |
| [DBLP](../dblp/upstream-quirks.md) | 1 | 1 |
| [GLEIF](../gleif/upstream-quirks.md) | 0.95 | 3 |
| [Dryad](../dryad/upstream-quirks.md) | 0.5 | 2 |
| [Figshare](../figshare/upstream-quirks.md) | 0.9 | 4 |
| [NIH RePORTER](../nihreporter/upstream-quirks.md) | 1 | 1 |
| [Dataverse](../dataverse/upstream-quirks.md) | 1 | 5 |
| [Software Heritage](../softwareheritage/upstream-quirks.md) | 1/30 | 1 |
| [Open Policy Finder](../openpolicyfinder/upstream-quirks.md) | no pace cap | 10 |
| [OSF Preprints](../osfpreprints/upstream-quirks.md) | 1 | 2 |
| [Gateway to Research](../ukrigtr/upstream-quirks.md) | 2 | 2 |
| [CORE](../core/upstream-quirks.md) | 0.15 | 1 |
| [RAiD](../raid/upstream-quirks.md) | 2 | 2 |
| [NSF Award Search](../nsfawards/upstream-quirks.md) | 2 | 2 |
| [Mir@bel](../mirabel/upstream-quirks.md) | 1 | 2 |
| [MeSH](../mesh/upstream-quirks.md) | 2 | 2 |
| [Lobid-GND](../lobidgnd/upstream-quirks.md) | 2 | 2 |
| [Identifiers.org](../identifiersdotorg/upstream-quirks.md) | 1 | 2 |
| [HK-dir kanalregister](../hkdir/upstream-quirks.md) | 1 | 2 |
| [Signposting](../signposting/upstream-quirks.md) | 2 | 2 |
| [JUFO](../jufo/upstream-quirks.md) | 2 | 2 |
| [PubMed](../pubmed/upstream-quirks.md) | 3 | 2 |
| [re3data](../re3data/upstream-quirks.md) | 2 | 1 |
| [VIAF](../viaf/upstream-quirks.md) | 2 | 2 |
| [NASA ADS](../nasads/upstream-quirks.md) | 1 | 1 |
| [BASE](../base/upstream-quirks.md) | 1 | 1 |
| [Open Library](../openlibrary/upstream-quirks.md) | 1 | 1 |
| [OpenAPC](../openapc/upstream-quirks.md) | 2 | 5 |
| [JCT](../jct/upstream-quirks.md) | 1 | 2 |
| [Open Textbook Library](../opentextbooklibrary/upstream-quirks.md) | 2 | 4 |
| [iCite](../icite/upstream-quirks.md) | 2 | 3 |
| DOAB | no pace cap | 10 |
| OAPEN Library | no pace cap | 10 |
| [OpenStax](../openstax/upstream-quirks.md) | 2 | 2 |
| [PubTator 3](../pubtator/upstream-quirks.md) | 3 | 2 |
| [NSSD](../nssd/upstream-quirks.md) | 1 | 2 |
| [Yiigle](../yiigle/upstream-quirks.md) | 1 | 2 |
| Wanfang | no pace cap | 10 |

The numbers are the defaults in each settings class, and a constructor
argument or an environment variable overrides them. Open Policy Finder sets
no pace of its own; its concurrency default is the core value of 10.

`max_requests_per_second` sets the overall pace, `max_concurrency` bounds
requests in flight, and `rate_limits` assigns a pace to a class of requests
that a client routes separately, such as OpenAlex semantic search or the
Wikidata SPARQL route. Set a class to `None` to remove its cap. After a
response, the
OpenAlex and Crossref clients expose the rate-limit headers the API sent as
the read-only `client.last_rate_limit_headers`.

Three clients have limits that the API controls, and their pages document the
details: [Crossref](../crossref/upstream-quirks.md#exceptions) (polite pool and
`CROSSREF_MAILTO`), [OpenAlex](../openalex/upstream-quirks.md) (keyed access and the
daily budget 429), and [OpenAIRE](../openaire/upstream-quirks.md) (anonymous versus
registered quota). The [Semantic Scholar](../semanticscholar/upstream-quirks.md)
page covers its shared keyless pool, which answers 429 when busy.

## When a record fails validation

`ValidationError` means the API answered, but the payload did not fit the
model. The exception carries the untouched payload in `.raw`, the pydantic
error in `.error`, and the model name in `.model_name`. You can wrap your
own payload with `validate_model` to get the same exception:

```python
from bibliofabric import validate_model, ValidationError
from bibliofabric.crossref.models import Journal

try:
    validate_model(Journal, {"title": 5})
except ValidationError as error:
    print("model:", error.model_name)
    print("raw:", error.raw)
    print("first message:", error.error.errors()[0]["msg"])
```

```text
model: Journal
raw: {'title': 5}
first message: Input should be a valid list
```

A `get()` call raises the same exception, with the request and response
attached, when the answer carries none of the keys that the model declares. What
the models accept and where the raw JSON lives on a model is covered in
[Results and models](results.md).

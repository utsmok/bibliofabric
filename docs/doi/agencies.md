---
title: "DOI: Registration agencies"
---

# Registration agencies

Every DOI is registered with exactly one registration agency (RA). The proxy
answers `GET /ra/{doi}` with a JSON list that names it. `client.agencies()`
sends that request and returns `AgencyAnswer` models. Later blocks reuse
this `client`.

```python
from bibliofabric.doi import DoiClient

client = DoiClient()
```

## Look up one DOI

```python
answer = await client.agency("10.1038/nature12373")
print(answer.doi, "->", answer.agency)
```

```text
10.1038/nature12373 -> Crossref
```

The argument can be a bare DOI, a `https://doi.org/` URL, or a `doi:`
string. The client strips the wrapper and the whitespace around the DOI
name, and sends the rest. It does not reject a malformed string, because the
proxy answers a malformed string with `status: "Invalid DOI"` instead of an
error. A query string or fragment in the URL is cut first, as in
`https://doi.org/10.1038/nature12373?from=mail`. The full normalization
rules live in [Identifiers](../guide/identifiers.md).

## Look up many DOIs

```python
dois = ["10.1038/nature12373", "10.5281/zenodo.1238808", "10.1400/56174"]
answers = await client.agencies(dois)
print([(a.doi, a.agency) for a in answers])
```

```text
[('10.1038/nature12373', 'Crossref'), ('10.5281/zenodo.1238808', 'DataCite'), ('10.1400/56174', 'mEDRA')]
```

`agencies()` joins the DOIs with commas into one request. A request holds at
most 100 DOIs and stays under 4000 path characters counting the `ra/`
prefix,
so a list of long DOIs takes more, smaller requests. The result order
follows the request order across requests.

A longer URL would fail. The proxy answered HTTP 414 (URI Too Long) for a
500-DOI request.

## Read status answers

```python
answers = await client.agencies(["10.9999/nope", "not-a-doi"])
print([(a.doi, a.status, a.agency) for a in answers])
```

```text
[('10.9999/nope', 'DOI does not exist', None), ('not-a-doi', 'Invalid DOI', None)]
```

The proxy answers HTTP 200 in every case. A known DOI carries an
agency name; an unknown or malformed one carries a `status` string instead:

| Input | Answer |
|---|---|
| Known DOI | `agency` is the agency name (`Crossref`, `DataCite`, `mEDRA`, and the other agencies) |
| Unregistered DOI | `status` is `DOI does not exist` |
| Malformed string | `status` is `Invalid DOI` |
| Unknown prefix | `status` is `Unknown` |

`AgencyAnswer` models both shapes. `agency` is `None` when `status` is set.
Nothing raises for an unknown or malformed DOI. Decide from `answer.agency`
or `answer.status`.

Two inputs raise before a request is sent. An empty list raises
`ConfigurationError`, and so does a blank DOI.

## How a DOI travels in the path

The client percent-encodes every DOI before it enters the path, because the
proxy decodes the path before it matches the DOI. `10.1000/a#b` travels as
`/ra/10.1000/a%23b`. A comma inside a DOI travels as `%2C`, so it does not
split the list.

## The model

| Field | Content |
|---|---|
| `doi` | The DOI as echoed by the proxy (wire name `DOI`) |
| `agency` | The agency name, or `None` for a status answer (wire name `RA`) |
| `status` | The error string, or `None` for a known DOI |

Unknown extra fields pass through (`extra="allow"`). Every entry of the
answer is validated. A body that is not a list raises `APIError` with the
request and response attached, and an entry that is not an object raises
`ValidationError`. When the answer is an empty list, `agency()` raises
`APIError` too, because one DOI always produces one entry.

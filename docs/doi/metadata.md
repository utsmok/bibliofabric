# Metadata

Content negotiation turns a plain DOI URL into a metadata endpoint. Send an
`Accept` header to `GET https://doi.org/{doi}`, and the resolver redirects
to the data server of the registration agency, which answers the metadata in
the requested format. `client.content()` sends the request, follows the
redirect, and parses the answer. Later blocks reuse this `client`.

```python
from bibliofabric.doi import BIBTEX, CSL_JSON, DoiClient

client = DoiClient()
```

## Get CSL JSON

```python
item = await client.csl("10.1038/nature12373")
print(item.title)
print("in", item.container_title)
```

```text
Nanometre-scale thermometry in a living cell
in Nature
```

Three shortcuts return one representation with a typed answer and no union.
`client.csl(doi)` returns a `CslItem`, `client.datacite(doi)` a
`DataciteRecord`, and `client.schema_org(doi)` a `SchemaOrgThing`. The
general method `client.content(doi, media_type)` returns the parsed model
for a JSON media type and the text for every other type.

## Get DataCite and schema.org records

```python
record = await client.datacite("10.5281/zenodo.1238808")
print(record.publisher, record.publication_year)

thing = await client.schema_org("10.5281/zenodo.1238808")
print(thing.type, thing.name)
```

```text
{'name': 'Zenodo'} 2018
SoftwareSourceCode SJCross/ModularImageAnalysis: Version 0.5.1
```

The publisher of a DataCite record travels as a JSON object as well as a
string, so `publisher` is typed `str | dict`. Each of the three models pins
the identity fields and allows every other field through, because all three
schemas are large and open.

## Get BibTeX, RIS, or XML as text

```python
bibtex = await client.text("10.5281/zenodo.1238808", BIBTEX)
print(bibtex)
```

```text
@misc{https://doi.org/10.5281/zenodo.1238808,
  doi = {10.5281/ZENODO.1238808},
  url = {https://zenodo.org/record/1238808},
  author = {Cross, Stephen},
  title = {SJCross/ModularImageAnalysis: Version 0.5.1},
  publisher = {Zenodo},
  year = {2018},
  copyright = {Open Access}
}
```

`client.text(doi, media_type)` returns any non-JSON representation as text.
Passing a JSON media type to `text()` raises `ConfigurationError`, because
those parse into typed models.

## The media type catalog

Import the strings from `bibliofabric.doi.media_types` instead of typing
them by hand. `CSL_JSON` in the block above is one of them:

| Constant | Media type | Crossref | DataCite | mEDRA |
|---|---|---|---|---|
| `CSL_JSON` | `application/vnd.citationstyles.csl+json` | yes | yes | yes |
| `DATACITE_JSON` | `application/vnd.datacite.datacite+json` | no | yes | no |
| `DATACITE_XML` | `application/vnd.datacite.datacite+xml` | no | yes | no |
| `SCHEMAORG_JSONLD` | `application/vnd.schemaorg.ld+json` | no | yes | no |
| `UNIXREF_XML` | `application/vnd.crossref.unixref+xml` | yes | no | no |
| `UNIXSD_XML` | `application/vnd.crossref.unixsd+xml` | yes | no | no |
| `ONIX_DOI_XML` | `application/vnd.medra.onixdoi+xml` | no | no | yes |
| `BIBTEX` | `application/x-bibtex` | yes | yes | yes |
| `RIS` | `application/x-research-info-systems` | yes | yes | yes |
| `BIBLIOGRAPHY` | `text/x-bibliography` | yes | yes | yes |
| `RDF_XML` | `application/rdf+xml` | yes | no | yes |
| `TURTLE` | `text/turtle` | yes | no | yes |

`AGENCY_SUPPORT` carries the same matrix as data. The matrix was checked
against one DOI of each agency on 2026-11-28. It differs from the table of
the DOI Foundation page for RIS and for the two RDF formats. See
[upstream quirks](upstream-quirks.md#content-negotiation).

Requesting a type the agency does not serve raises `APIError` with the
agency's error body, for example a DataCite DOI with `UNIXREF_XML` or a
Crossref DOI with `SCHEMAORG_JSONLD`. The status is 406 in most cases.

## How the answer is parsed

`content()` parses the three JSON media types into models. `CSL_JSON`
becomes a `CslItem`, `DATACITE_JSON` a `DataciteRecord`, and
`SCHEMAORG_JSONLD` a `SchemaOrgThing`. Every other media type returns its
text unchanged (BibTeX, RIS, the XML dialects, formatted citations).

A media type may carry parameters. The client reads the type before the
semicolon, so `f"{CSL_JSON}; charset=utf-8"` parses like `CSL_JSON`.

`content()` also compares the answered `Content-Type` with the requested
media type, again without parameters. A DOI without a metadata server
redirects to the publisher's HTML page; answering that page for a BibTeX
request raises `APIError` instead of returning HTML as metadata.

When the agency answers HTTP 204, `content()` returns `None`.

## Get the raw bytes

```python
body = await client.raw("10.1038/nature12373", CSL_JSON)
print(body[:60])

payload = await client.raw("10.1038/nature12373", CSL_JSON, follow_redirects=True)
print(payload[:60])
```

```text
b'<html><head><title>Handle Redirect</title></head>\n<body><a h'
b'{"indexed":{"date-parts":[[2026,11,27]],"date-time":"2026-11'
```

With the default setting, `raw()` returns the body of the resolver's 302, a
small HTML page titled "Handle Redirect" that links to the data server of
the agency. Pass `follow_redirects=True` to receive the bytes of the
metadata itself. The method returns bytes only. To read the `Location`
header of the redirect, call `resolve()`. Crossref re-indexes its records,
so the metadata bytes you see will differ from the ones above.

The `DOI_FOLLOW_REDIRECTS` setting is off by default. `content()` always
follows the redirect, and `raw()` follows it only when the setting is on or
you pass `follow_redirects=True`.

## Reference pages

- DOI Foundation, [DOI content negotiation](https://citation.doi.org/docs.html): the format matrix and response codes.
- Crossref, [Content negotiation](https://www.crossref.org/documentation/retrieve-metadata/content-negotiation/): the Crossref formats and how the resolver redirects to the `/transform` route.
- mEDRA answers content negotiation from its own server, `data.medra.org`. The DOI Foundation page documents its ONIX for DOI type.

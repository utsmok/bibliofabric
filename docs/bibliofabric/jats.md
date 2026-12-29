---
title: "JATS full text"
---

# JATS full text

Europe PMC serves the full text of an open access article as JATS, an XML
vocabulary for journal articles. The `jats` module reads the parts of that
document that carry structured metadata into typed models: the byline with
ORCID iDs and ROR affiliations, the reference list with DOIs, funding,
keywords, the abstract sections, and the declared supplementary files. It
uses the standard library `ElementTree` and reads any JATS article, with or
without a default namespace.

The module leaves the body alone. Call `text()` on an element when you need
a paragraph as plain text.

## Read an article

```python
import asyncio
from bibliofabric.europepmc import EuropePmcClient


async def main() -> None:
    async with EuropePmcClient() as client:
        article = await client.articles.full_text("PMC1817752")
        print(article.doi, article.year, len(article.authors))


asyncio.run(main())
```

`full_text` fetches the document that `full_text_xml` returns as text and
parses it. A document you already hold parses the same way:

```python
from bibliofabric.jats import parse_jats

article = parse_jats(xml_text)
```

The root must be an `article`. Malformed XML raises `ValidationError` with
the document attached. So does a `pmc-articleset` wrapper, which is how
NCBI's `efetch` for the `pmc` database wraps several articles: take the
`article` element out of the wrapper before you parse.

## What the read contains

`parse_jats` returns a `JatsArticle`:

| Field | Contents |
|---|---|
| `article_ids` | Each `article-id` by its `pub-id-type`, for example `doi`, `pmid` and `pmcid` |
| `doi` | The DOI, normalised, or `None` when the document carries none |
| `title` | The article title with markup removed |
| `abstract_sections` | One `JatsSection` (`title`, `lang`, `text`) per section of a structured abstract |
| `keywords` | Every `kwd` of the document |
| `contributors` | Every contributor in document order, authors and editors alike |
| `authors` | The contributors whose type is `author` |
| `affiliations` | Every `aff` under the article metadata and the contributor groups |
| `references` | One `ReferenceInput` per reference |
| `funding` | One `JatsFunding` per `award-group` |
| `supplements` | One `JatsSupplement` per `supplementary-material` block |
| `year` | The publication year, by the `ppub`, `collection`, `pub`, `epub` order |
| `has_body` | `True` only when the document has both an `article-meta` and a `body` |

Each `JatsContrib` carries the name parts (`given`, `family`, `prefix`,
`suffix`) and a display string (`text`), the normalised `orcid`, a
`corresponding` flag, and the `JatsAff` entries that its affiliation
cross-references point at. A `JatsAff` carries its `text` without the label
and the identifiers, a map of `institution_ids` by type, and a `ror`
property for the Research Organization Registry id. A `JatsFunding` names
the `funding_source`, its `award_ids`, its `institution_ids` and its
`country`.

## Check the gate before you count

`has_body` separates a full article from a document that only looks like
one. An abstract-only record, and the stub that NCBI's `efetch` returns for
an article whose publisher withholds the full text, carry an `article-meta`
and no real `body`. Such a document declares no references and no
supplements, so a count of zero on it says nothing about the article. Read
`references` and `supplements` as facts only when `has_body` is `True`.

## References carry the fields a check compares

`references` holds `ReferenceInput` objects, the type that
[`check_references`](references.md) takes. Each one carries the DOI, title,
authors, year, venue, volume and pages that the markup states, so the
checker compares exact fields instead of parsing a printed line. When a
reference holds both a typeset `mixed-citation` and an `element-citation`,
the structured one is read. A reference with no structured DOI and no title
is parsed as a printed citation. A reference that yields neither is left
out, so `len(references)` can be smaller than the numbered list.

## Supplementary files are declared, not located

A `JatsSupplement` carries the `label` and the caption `text` of its
`supplementary-material` block, its `mime_types`, and an `href` when the
markup has one. The `href` is not always a downloadable address. A PMC
`xlink:href` is a bare filename that no public route serves as a file, and
LWW declares its supplements as an absolute `links.lww.com` link. To
download the files, use `EuropePmcClient.articles.supplementary_files`,
which returns the bundle.

## What the module leaves out

- Email addresses. They are personal data. The `corresponding` flag says
  who to write to without the address.
- Tables and figures.
- The body text. `text()` flattens any element you pass.
- Elsevier's full-text vocabulary, which is not JATS.

## Inline text

`text(element)` returns the text of an element with whitespace collapsed
and inline markup resolved. A `sup` marker is bracketed, because the marker
ties a value to its footnote. An `xref` is not bracketed, because JATS
prose supplies its own delimiters around a citation. A MathML `math`
element is replaced by its `alttext`.

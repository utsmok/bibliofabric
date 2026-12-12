---
title: "Reference checking"
---

# Reference checking

The `references` package checks a list of references against Crossref,
OpenAlex, and the DOI proxy, and tells you for each one whether it
verified, which fields disagree with the source records, and how serious
each disagreement is. It is the metadata layer behind a citation audit:
before you can judge a citation, you need to know that the work exists and
that the bibliographic details match.

`checked_bibtex` is the second helper. It builds a BibTeX entry for one DOI
from the Crossref record and lists the fields that OpenAlex disputes.

## Check a list of references

`check_references` accepts DOIs, structured references, and raw citation
strings. Strings are parsed for a DOI, a year, an author block, and a
title; parse what you can and pass the rest explicitly when a citation is
ambiguous.

```python
import asyncio
from bibliofabric.references import ReferenceInput, check_references


async def main() -> None:
    results = await check_references(
        [
            "Kucsko, G., Maurer, P. C. (2013). Nanometre-scale thermometry "
            "in a living cell. Nature, 500, 54-58.",
            "10.7717/peerj.4375",
            ReferenceInput(
                title="The state of OA",
                authors=("Piwowar, H.", "Priem, J."),
                year=2018,
                venue="PeerJ",
            ),
        ]
    )


asyncio.run(main())
```

Pass the clients themselves when you want to share one client or its
settings across calls; otherwise the checker builds the three clients from
default settings and closes only the ones it built. `concurrency` bounds
how many references resolve at once (4 by default).

## What a result says

Each reference comes back as a `ReferenceCheck`:

| Field | Contents |
|---|---|
| `reference` | The `ReferenceInput` that was checked |
| `status` | `verified`, `mismatch`, `not_found`, or `error` |
| `label` | `major`, `minor`, or `None` |
| `sources` | One `SourceMatch` per source queried |
| `discrepancies` | Every disagreeing field, with expected and found values |
| `error` | The exception, when the status is `error` |

A reference with a DOI is resolved through the DOI proxy and looked up by
DOI in both metadata sources. A reference with only a title is searched for
in Crossref (`query.bibliographic`, with the author family names) and in
OpenAlex (`search`), and each source's best-scoring candidate counts as
the match. The score weighs title similarity, author coverage, and year
agreement; a candidate below a title-similarity floor never counts, so a
year-and-authors coincidence cannot match a wrong paper.

| Status | Meaning |
|---|---|
| `verified` | Matched in the queried sources with no disagreeing fields |
| `mismatch` | Matched, but at least one field disagrees |
| `not_found` | The DOI does not resolve, or no source produced a match |
| `error` | A request failed; `error` carries the exception |

The label groups the discrepancies: the DOI, the title, and the authors
are `major`; the venue name, the year, the volume, and the pages are
`minor`. A result that was not found is `major`. An `error` result has no
label: a throttled request says nothing about the reference, so treat
`error` as its own bucket and retry. Throttling and API failures never
surface as `not_found`.

## Build a checked BibTeX entry

```python
from bibliofabric.references import checked_bibtex

checked = await checked_bibtex("10.1038/nature12373")
print(checked.bibtex)  # the BibTeX entry from Crossref metadata
print(checked.discrepancies)  # what OpenAlex reports differently
print(checked.label)  # None when the two sources agree
```

The entry comes from the Crossref record through the export writers, so it
carries what Crossref publishes. The record is then compared with the
OpenAlex record of the same DOI, and every disagreement is listed with its
severity. A DOI that OpenAlex does not know adds one minor discrepancy;
a DOI that Crossref does not know raises `NotFoundError`, because without
a Crossref record there is no entry to build.

## Sync code

Every client ships an async client and a sync twin, and the checker
follows the same split. The import above gives you the async functions;
sync code imports the twins:

```python
from bibliofabric.references import check_references_sync, checked_bibtex_sync
```

## Limits of the citation string parser

The parser recognizes the two layouts that dominate reference lists:
`Authors (Year). Title. Venue.` and `Authors. Title. Venue. Year.`. It
extracts a DOI and a year by pattern, splits the author block on commas,
ampersands, and `and`, and reads the venue from the text after the year.
It never invents fields: a citation it cannot segment produces a reference
with only a title, and the check still runs on the title search.

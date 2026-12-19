---
title: Export works to other tools
---

# Export works to other tools

The export writers turn works from any client into the four file formats
that bibliography and science-mapping tools read: BibTeX, RIS, Web of
Science tagged plaintext, and the bibliometrix data frame layout. They
cover Zotero and EndNote (RIS), JabRef and BibTeX-aware LaTeX toolchains
(BibTeX), VOSviewer and Biblioshiny (WoS plaintext), and bibliometrix or
litstudy (the bibliometrix layout).

The writers are lossy. Each one reads a source-neutral record, the
`ExportRecord`, and drops every field its format cannot carry. The tables
below name what each writer drops or reshapes.

## Exporting works

Import the writers from `bibliofabric.export` and pass them the work
models as they come out of a client. Importing the client package
registers its adapter, so `as_record` can convert its models:

```python
from bibliofabric.crossref import CrossrefClient
from bibliofabric.export import to_bibtex, to_ris, to_wos, to_bibliometrix

works = []  # result objects from a Crossref works query
bibtex_source = to_bibtex(works)
ris_source = to_ris(works)
wos_source = to_wos(works)
rows = to_bibliometrix(works)  # one dict per work; feed to pandas.DataFrame
```

The same calls accept `ExportRecord` objects built by hand, so you can
export works from a client that has no adapter yet. A client registers
its adapter in its own `export` module; thirty-two clients ship one,
including OpenAlex, Crossref, DataCite, DOI, Europe PMC, PubMed, arXiv,
and Zenodo.

Citation keys in BibTeX are the first author's family name, the year, and
the first title word, with `a`, `b`, ... suffixes on collisions. The same
list of works always produces the same keys.

## What each writer drops

The writers read these `ExportRecord` fields: title, type, authors
(name, family, given, ORCID, affiliations), year, date, venue,
venue abbreviation, volume, issue, first and last page, publisher, DOI,
URL, ISSNs, ISBNs, PMID, arXiv id, abstract, keywords, language,
license, references, cited-by count, funders, and the source identifiers.

### BibTeX

| ExportRecord field | What happens to it |
|---|---|
| authors (name, family, given) | kept as `author`, ORCIDs dropped |
| affiliations | dropped |
| venue | `journal` for journal-like types, `booktitle` otherwise |
| doi, url, issns, isbns, abstract, keywords, language | kept as non-standard keys that Zotero, JabRef, and biblatex read |
| year, volume, issue, first and last page, publisher, title | kept |
| date | dropped, only `year` survives |
| venue abbreviation, pmid, arxiv id, license, references, cited-by count, funders, source identifiers | dropped |
| type | mapped to an entry type; dataset and software become `@misc`, preprint becomes `@unpublished` |

### RIS

The writer emits LF line endings. Zotero and EndNote both read that
variant; the old spec text asks for CRLF, which no current tool needs.
Values that contain line breaks are flattened to single spaces, so
every tag stays on one line.

| ExportRecord field | What happens to it |
|---|---|
| authors (name, family, given) | one `AU` line each, ORCIDs dropped |
| affiliations | dropped |
| venue | duplicated into `T2` and `JO`, because readers differ on which tag they use |
| venue abbreviation | written as `J2` |
| year, date | `PY` and `DA`; `DA` carries the date with slashes instead of dashes |
| issns, isbns | `SN`, one per line |
| doi, url, abstract, keywords, language, publisher, title, volume, issue, first and last page | kept under their RIS tags |
| pmid, arxiv id, license, references, cited-by count, funders, source identifiers | dropped |
| type | mapped to a `TY` value; preprint becomes `UNPD`, software becomes `COMP` |

### Web of Science tagged plaintext

The writer emits the `FN`/`VR` header, one block per work, and `EF`, with
CRLF line endings, in the form that `bibliometrix::convert2df(dbsource =
"wos", format = "plaintext")` and VOSviewer read. Multi-line fields
repeat their two-letter tag on every line.

| ExportRecord field | What happens to it |
|---|---|
| authors (name, family, given) | `AU` with initials followed by `AF` with full names, ORCIDs dropped |
| affiliations | `C1`, one line per author and affiliation |
| authors' ORCIDs | `OI` as bare ORCIDs, not the resolver URLs of real exports |
| keywords | duplicated into `DE` and `ID`, because real exports split author keywords from Keywords Plus |
| references | `CR` as free text; they are usually DOIs, not the author-year-page shape of real exports |
| doi | `DI`, and `UT` as `doi:<doi>` because no WoS id exists |
| pmid, year, volume, issue, first and last page, venue, title, abstract, language | `PM`, `PY`, `VL`, `IS`, `BP`, `EP`, `SO`, `TI`, `AB`, `LA`; the publisher is dropped, since WoS plaintext has no publisher tag |
| license, venue abbreviation, arxiv id, funders, source identifiers | dropped, except that `UT` and `CR` carry DOIs |
| cited-by count | `TC` |
| type | mapped to `PT` and `DT`; software keeps the invented `DT Software`, other becomes `Article` |

### Bibliometrix data frame

Each row uses the column names that `oa2bibliometrix()` in openalexR
produces: upper case values, multi-valued fields joined with `;`, and a
`DB` column that names the source. The columns are `AU`, `TI`, `AB`,
`SO`, `DT`, `DE`, `ID`, `C1`, `RP`, `CR`, `DB`, `DI`, `JI`, `J9`, `LA`,
`VL`, `IS`, `BP`, `EP`, `PB`, `PY`, `TC`, `SR`, and `SR_FULL`.

| ExportRecord field | What happens to it |
|---|---|
| authors (name, family, given) | `AU`, upper cased, joined with `;` |
| affiliations | `C1`, and the first one also becomes `RP`; institution names as separate values are dropped |
| keywords | duplicated into `DE` and `ID` |
| venue abbreviation | `JI` and `J9` |
| doi, year, cited-by count, venue, title, abstract, language, publisher, volume, issue, first and last page | `DI`, `PY`, `TC`, `SO`, `TI`, `AB`, `LA`, `PB`, `VL`, `IS`, `BP`, `EP` |
| references | `CR`, joined with `;`; for OpenAlex works they are the bare OpenAlex ids, as openalexR does |
| source | `DB`, upper cased |
| url, issns, isbns, pmid, arxiv id, date, license, funders, ORCIDs | dropped |
| type | `DT`, the type string upper cased, as openalexR does |
| first author, year, venue | `SR` and `SR_FULL`, with `-a`, `-b`, ... suffixes on collisions |

## Exporting journals

A shortlist of journals exports with the venue writers. `ExportVenue`
carries the title, the ISSN-L, the ISSNs, the publisher, and the homepage
URL. The OpenAlex export module registers an `as_venue` adapter for the
`Source` model, the Crossref export module one for `Journal`; hand-built
`ExportVenue` objects work the same way:

```python
from bibliofabric.export import as_venue, venue_to_bibtex, venue_to_ris
from bibliofabric.openalex import Source

sources: list[Source] = []  # Source objects from an OpenAlex sources query
venues = [as_venue(source) for source in sources]
venue_to_bibtex(venues)  # @periodical entries
venue_to_ris(venues)  # TY  - JOUR records
```

BibTeX writes each venue as `@periodical`, the entry type for a
periodical as its own work. JabRef and biblatex import it, and readers
without a `@periodical` rule keep the fields. The citation key is the
first title word, with `a`, `b`, ... suffixes on collisions. RIS writes a
`TY  - JOUR` record whose journal name appears in `TI`, `JO`, and
`JF`, one `SN` per ISSN with the ISSN-L first, and `PB` and `UR` for
the publisher and homepage URL. LF line endings, as for works.

Both writers keep every `ExportVenue` field. The lossy part is the
source's remaining fields, which no venue layout carries: OpenAlex
metrics, OA and topic flags, and alternate titles; Crossref coverage
counts and ISSN types.

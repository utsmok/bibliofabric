---
title: Identifiers
---

# Identifiers

`bibliofabric.ids` holds the canonical identifier normalizers shared by all
clients. They never URL-encode; clients add API-specific encoding on top.

| Function | Behavior |
|---|---|
| `normalize_doi` | Strips `https://doi.org/`, `dx.doi.org`, and `doi:` prefixes, trims, lowercases |
| `is_doi` | Whether the value looks like a bare DOI |
| `is_lei` | Whether the value is a 20-character LEI (ISO 17442) whose two check digits pass the MOD 97-10 test |
| `is_raid` | Whether the value looks like a RAiD handle path (`prefix/suffix`, ISO 23527) |
| `normalize_ark` | Canonical `ark:NAAN/Name` form (`ark:13030/tf5p30086k`); accepts the `ark:/` spelling, `n2t.net` and `arks.org` URLs, and any URL carrying the ARK after a slash; per the ARK spec, hyphens disappear, the label and the NAAN lowercase, `%` escapes uppercase, and the Name keeps its case, because ARK names are case-sensitive |
| `is_ark` | Whether the value is a well-formed ARK: a betanumeric NAAN, a slash, and a Name of ARK characters with at least one non-structural character |
| `normalize_swhid` | Core `swh:1:<type>:<hash>` lowercased; qualifiers are preserved, because origin URLs and paths are case-sensitive; strips `archive.softwareheritage.org` URLs |
| `is_swhid` | Whether the value is a valid SWHID (v1): a core identifier plus optional `origin`, `visit`, `anchor`, `path`, `lines`, and `bytes` qualifiers, each at most once; `visit` points at a snapshot, `anchor` at a directory, revision, release, or snapshot, and a content carries at most one of `lines` and `bytes` |
| `normalize_spdx` | SPDX expression with `AND`, `OR`, and `WITH` uppercased and whitespace collapsed; license ids keep their case, because the module does not ship the SPDX license list |
| `is_spdx` | Whether the value is a structurally valid SPDX expression: ids (`MIT`, `LicenseRef-...`, a trailing `+`), the three keywords, and balanced parentheses |
| `normalize_orcid` | Strips prefixes, returns the hyphenated 16-character form |
| `normalize_ror` | Strips `https://ror.org/`, `https://www.ror.org/`, `http://www.ror.org/`, and `ror:` prefixes, lowercases |
| `normalize_issn` | Returns the hyphenated uppercase form (`2049-3630`); accepts ISSN Portal URLs such as `https://portal.issn.org/resource/ISSN/2049-3630` |
| `normalize_lei` | Bare 20-character code in upper case; strips `search.gleif.org/#/records/` links in either scheme, and removes hyphens and spaces |
| `normalize_raid` | Bare handle path (`10.26259/488751`); strips `raid.org` and `raid.org.au` resolver URLs in either scheme and keeps the suffix case, because handle suffixes are case-sensitive |
| `normalize_isbn` | A valid ISBN-10 converts to its 978-prefixed ISBN-13 with a recomputed check digit; anything else comes back with hyphens and spaces removed and uppercased |
| `normalize_isni` | Four groups of four characters (`0000 0001 2109 7254`) |
| `normalize_arxiv` | Bare id, lowercased, so the version suffix normalizes too (`1706.03762V1` to `1706.03762v1`) |
| `normalize_pmid` | Bare digits; strips `https://pubmed.ncbi.nlm.nih.gov/`, `pubmed:`, `pmid:` |
| `normalize_pmcid` | `PMC1234567`; bare digits get the `PMC` prefix |
| `normalize_wikidata_qid` | `Q42` or a property id such as `P3153`; strips `wikidata:`, `wd:`, wikidata.org URLs (with or without `www`), `Property:` URLs, a `#fragment`, and a `?query` |
| `normalize_gnd` | Bare id; a trailing `x` check digit becomes `X` |
| `normalize_viaf` | Bare cluster number without leading zeros |
| `strip_url_prefix` | Removes the first matching prefix, case-insensitively |

The normalizers that strip URL prefixes also remove a `#fragment` and a
`?query` before trailing slashes, so a resolver URL with trailing slash
normalizes like the bare id (`normalize_isbn`, `normalize_isni`).
`normalize_doi` removes a `#fragment` and a `?query` whether or not the value
carried a resolver prefix. Digit checks
reject non-ASCII digits such as `²` instead of raising `ValueError`.

The package root exports every `normalize_*` function, `is_ark`, `is_doi`,
`is_lei`, `is_raid`, `is_spdx`, and `is_swhid`; `strip_url_prefix` and
`SWHID_TYPES` (the object types of a core SWHID, re-exported by
`bibliofabric.softwareheritage.dialect`) are importable from `bibliofabric.ids`
only.

## API reference

::: bibliofabric.ids

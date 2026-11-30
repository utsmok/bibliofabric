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
normalizes like the bare id (`normalize_isbn`, `normalize_isni`). Digit checks
reject non-ASCII digits such as `²` instead of raising `ValueError`.

The package root exports every `normalize_*` function, `is_doi`, `is_lei`,
and `is_raid`; `strip_url_prefix` is importable from `bibliofabric.ids` only.

## API reference

::: bibliofabric.ids

"""Canonical identifier normalization shared by bibliofabric-family clients.

Clients add API-specific encoding on top of these normalizers; the normalizers
themselves never URL-encode. Each one strips the resolver URLs and scheme
prefixes its identifier is written with and returns the canonical form. A
value that does not match the known shape comes back stripped and tidied, so
unvetted API fields can pass through without raising.
"""

import re
from collections.abc import Iterable

_DOI_PREFIXES = (
    "https://doi.org/",
    "http://doi.org/",
    "https://dx.doi.org/",
    "http://dx.doi.org/",
    "doi:",
)
_ORCID_PREFIXES = ("https://orcid.org/", "http://orcid.org/", "orcid:")
_ROR_PREFIXES = (
    "https://ror.org/",
    "http://ror.org/",
    "https://www.ror.org/",
    "http://www.ror.org/",
    "ror.org/",
    "www.ror.org/",
    "ror:",
)
_ISBN_PREFIXES = (
    "https://www.worldcat.org/isbn/",
    "urn:isbn:",
    "isbn:",
)
_ISNI_PREFIXES = (
    "https://isni.org/isni/",
    "http://isni.org/isni/",
    "https://isni.org/",
    "http://isni.org/",
    "isni:",
)
_ISSN_PREFIXES = (
    "https://portal.issn.org/resource/issn/",
    "http://portal.issn.org/resource/issn/",
    "https://issn.org/issn/",
    "http://issn.org/issn/",
    "https://www.issn.org/issn/",
    "http://www.issn.org/issn/",
    "urn:issn:",
    "issn:",
    "issn ",
)
_ARXIV_PREFIXES = (
    "https://arxiv.org/abs/",
    "http://arxiv.org/abs/",
    "https://export.arxiv.org/abs/",
    "arxiv:",
)
_PMID_PREFIXES = (
    "https://pubmed.ncbi.nlm.nih.gov/",
    "http://pubmed.ncbi.nlm.nih.gov/",
    "https://www.ncbi.nlm.nih.gov/pubmed/",
    "pubmed:",
    "pmid:",
)
_PMCID_PREFIXES = (
    "https://pmc.ncbi.nlm.nih.gov/articles/",
    "http://pmc.ncbi.nlm.nih.gov/articles/",
    "https://www.ncbi.nlm.nih.gov/pmc/articles/",
    "http://www.ncbi.nlm.nih.gov/pmc/articles/",
    "pmcid:",
    "pmc:",
)
_WIKIDATA_PREFIXES = (
    "https://www.wikidata.org/wiki/Property:",
    "http://www.wikidata.org/wiki/Property:",
    "https://wikidata.org/wiki/Property:",
    "http://wikidata.org/wiki/Property:",
    "https://www.wikidata.org/wiki/",
    "http://www.wikidata.org/wiki/",
    "https://wikidata.org/wiki/",
    "http://wikidata.org/wiki/",
    "https://www.wikidata.org/entity/",
    "http://www.wikidata.org/entity/",
    "https://wikidata.org/entity/",
    "http://wikidata.org/entity/",
    "wikidata:",
    "wd:",
    "property:",
)
_GND_PREFIXES = ("https://d-nb.info/gnd/", "http://d-nb.info/gnd/", "gnd:")
_VIAF_PREFIXES = ("https://viaf.org/viaf/", "http://viaf.org/viaf/", "viaf:")

_RAID_PREFIXES = (
    "https://raid.org.au/",
    "http://raid.org.au/",
    "https://www.raid.org.au/",
    "http://www.raid.org.au/",
    "https://raid.org/",
    "http://raid.org/",
    "https://www.raid.org/",
    "http://www.raid.org/",
    "https://hdl.handle.net/",
    "http://hdl.handle.net/",
    "https://handle.net/",
    "http://handle.net/",
    "www.raid.org.au/",
    "www.raid.org/",
    "raid.org.au/",
    "raid.org/",
    "raid:",
)

_ORCID_LENGTH = 16
_ISSN_LENGTH = 8
_ISBN_10_LENGTH = 10
_LEI_PREFIXES = (
    "https://search.gleif.org/#/records/",
    "http://search.gleif.org/#/records/",
    "https://search.gleif.org/#/record/",
    "http://search.gleif.org/#/record/",
    "https://api.gleif.org/api/v1/lei-records/",
    "http://api.gleif.org/api/v1/lei-records/",
    "lei:",
)
_ISNI_LENGTH = 16
_LEI_LENGTH = 20
_DIGITS_X = "0123456789X"

_DOI_PATTERN = re.compile(r"^10\.\d{4,9}/\S+$")

#: A bare RAiD handle path (ISO 23527): a dotted digit prefix, a slash, and a
#: suffix of letters, digits, dots, underscores, and hyphens.
_RAID_PATTERN = re.compile(r"\d+(?:\.\d+)+/[A-Za-z0-9][A-Za-z0-9._-]*")


def _compact(value: str) -> str:
    """Drop hyphens and spaces and uppercase, so an ``x`` check digit becomes ``X``."""
    return value.replace("-", "").replace(" ", "").upper()


def _is_ascii_digits(value: str) -> bool:
    """Whether ``value`` is one or more ASCII digits.

    Unicode digits such as ``²`` pass ``str.isdigit()`` but crash ``int()``,
    so the digit checks below must reject them.
    """
    return bool(value) and value.isascii() and value.isdigit()


def _tidy(value: str) -> str:
    """Drop a trailing ``#fragment`` or ``?query``, then any trailing slashes.

    Applied after URL prefixes are stripped, so ``https://.../id#frag`` and
    ``https://.../id/`` tidy to the bare identifier.
    """
    return value.partition("#")[0].partition("?")[0].rstrip("/")


def _isbn_13_check_digit(stem: str) -> str:
    """Return the ISBN-13 check digit of a 12-digit stem."""
    total = sum(
        (1 if index % 2 == 0 else 3) * int(digit) for index, digit in enumerate(stem)
    )
    return str((10 - total % 10) % 10)


def _is_valid_isbn_10(isbn10: str) -> bool:
    if (
        len(isbn10) != _ISBN_10_LENGTH
        or not _is_ascii_digits(isbn10[:-1])
        or isbn10[-1] not in _DIGITS_X
    ):
        return False
    total = sum(
        (10 - index) * (10 if digit == "X" else int(digit))
        for index, digit in enumerate(isbn10)
    )
    return total % 11 == 0


def _is_valid_lei_check(lei: str) -> bool:
    """Whether the code passes the ISO 7064 MOD 97-10 check of ISO 17442.

    The digits and letters (``A``=10 to ``Z``=35) form one number that must
    leave remainder 1 under MOD 97.
    """
    total = 0
    for char in lei:
        if char.isdigit():
            total = (total * 10 + int(char)) % 97
        else:
            total = (total * 100 + ord(char) - ord("A") + 10) % 97
    return total == 1


def strip_url_prefix(value: str, prefixes: Iterable[str]) -> str:
    """Remove the first matching prefix (case-insensitive) and trim whitespace."""
    stripped = value.strip()
    for prefix in prefixes:
        if stripped.lower().startswith(prefix.lower()):
            return stripped[len(prefix) :].strip()
    return stripped


def normalize_doi(value: str) -> str:
    """Return the bare DOI, lowercased: DOI names are case-insensitive.

    Resolver URLs lose their ``#fragment`` and ``?query`` parts.
    """
    raw = value.strip()
    stripped = strip_url_prefix(raw, _DOI_PREFIXES)
    stripped = _tidy(stripped) if stripped != raw else stripped.rstrip("/")
    return stripped.lower()


def is_doi(value: str) -> bool:
    """Whether the value looks like a bare DOI (``10.<suffix>/<name>``)."""
    return bool(_DOI_PATTERN.match(normalize_doi(value)))


def normalize_orcid(value: str) -> str:
    """Return the ORCID iD in hyphenated form (``0000-0002-1825-0097``)."""
    stripped = _tidy(strip_url_prefix(value, _ORCID_PREFIXES))
    compact = _compact(stripped)
    if (
        len(compact) == _ORCID_LENGTH
        and _is_ascii_digits(compact[:-1])
        and compact[-1] in "0123456789X"
    ):
        return "-".join(compact[index : index + 4] for index in range(0, 16, 4))
    return stripped


def normalize_ror(value: str) -> str:
    """Return the bare ROR id, lowercased.

    Accepts ``ror.org/``, ``www.ror.org/``, and ``ror:`` prefixes in either
    scheme.
    """
    return _tidy(strip_url_prefix(value, _ROR_PREFIXES)).lower()


def normalize_issn(value: str) -> str:
    """Return the ISSN in hyphenated uppercase form (``2049-3630``).

    ISSN Portal URLs and the printed ``ISSN 2049-3630`` form are accepted
    too, for example ``https://portal.issn.org/resource/ISSN/2049-3630``.
    """
    stripped = _tidy(strip_url_prefix(value, _ISSN_PREFIXES)).upper()
    compact = _compact(stripped)
    if (
        len(compact) == _ISSN_LENGTH
        and _is_ascii_digits(compact[:4])
        and _is_ascii_digits(compact[4:-1])
        and compact[-1] in "0123456789X"
    ):
        return f"{compact[:4]}-{compact[4:]}"
    return stripped


def normalize_isbn(value: str) -> str:
    """Return the ISBN in ISBN-13 form without hyphens (``9780306406157``).

    A valid ISBN-10 converts to its ``978``-prefixed ISBN-13 with a recomputed
    check digit. Any other value comes back compacted: hyphens and spaces
    removed, uppercased.
    """
    compact = _compact(_tidy(strip_url_prefix(value, _ISBN_PREFIXES)))
    if not _is_valid_isbn_10(compact):
        return compact
    stem = f"978{compact[:-1]}"
    return f"{stem}{_isbn_13_check_digit(stem)}"


def normalize_isni(value: str) -> str:
    """Return the ISNI as four groups of four characters (``0000 0001 2109 7254``)."""
    compact = _compact(_tidy(strip_url_prefix(value, _ISNI_PREFIXES)))
    if (
        len(compact) == _ISNI_LENGTH
        and _is_ascii_digits(compact[:-1])
        and compact[-1] in _DIGITS_X
    ):
        return " ".join(
            compact[index : index + 4] for index in range(0, _ISNI_LENGTH, 4)
        )
    return compact


def normalize_lei(value: str) -> str:
    """Return the bare 20-character LEI in upper case (``529900IYQRX2JSSIZA36``).

    Accepts ``search.gleif.org/#/records/`` links in either scheme; hyphens
    and spaces disappear like in :func:`normalize_isni`.
    """
    return _compact(_tidy(strip_url_prefix(value, _LEI_PREFIXES)))


def is_lei(value: str) -> bool:
    """Whether the value is a valid LEI (ISO 17442).

    A valid LEI has 20 ASCII letters and digits whose last two characters
    are the ISO 7064 MOD 97-10 check digits of the first 18.
    """
    lei = normalize_lei(value)
    return (
        len(lei) == _LEI_LENGTH
        and lei.isascii()
        and lei.isalnum()
        and _is_ascii_digits(lei[18:])
        and _is_valid_lei_check(lei)
    )


def normalize_raid(value: str) -> str:
    """Return the bare RAiD handle path (``10.26259/488751``), ISO 23527.

    Accepts ``raid.org`` and ``raid.org.au`` resolver URLs in either scheme;
    the suffix case is kept, because handle suffixes are case-sensitive.
    """
    return _tidy(strip_url_prefix(value, _RAID_PREFIXES))


def is_raid(value: str) -> bool:
    """Whether the value looks like a RAiD handle path (``prefix/suffix``)."""
    return bool(_RAID_PATTERN.fullmatch(normalize_raid(value)))


def normalize_arxiv(value: str) -> str:
    """Return the bare arXiv id, lowercased (``1706.03762v1``).

    The version suffix is lowercased too, so ``1706.03762V1`` becomes
    ``1706.03762v1``; old-style ids are lowercased as before.
    """
    return _tidy(strip_url_prefix(value, _ARXIV_PREFIXES)).lower()


def normalize_pmid(value: str) -> str:
    """Return the bare PubMed id (``12345678``)."""
    return _tidy(strip_url_prefix(value, _PMID_PREFIXES))


def normalize_pmcid(value: str) -> str:
    """Return the PubMed Central id as ``PMC1234567``; bare digits get the prefix."""
    stripped = _tidy(strip_url_prefix(value, _PMCID_PREFIXES))
    if _is_ascii_digits(stripped):
        return f"PMC{stripped}"
    return stripped.upper()


def normalize_wikidata_qid(value: str) -> str:
    """Return the Wikidata entity id as ``Q42`` (or a property id such as ``P3153``).

    Accepts ``www.wikidata.org`` and bare ``wikidata.org`` URLs, the
    ``Property:`` namespace (``https://www.wikidata.org/wiki/Property:P31``),
    and ``#fragment`` or ``?query`` suffixes on those URLs.
    """
    stripped = _tidy(strip_url_prefix(value, _WIKIDATA_PREFIXES))
    return stripped.upper()


def normalize_gnd(value: str) -> str:
    """Return the bare GND id (``118540258`` or ``4003233-9``), ``X`` check digits kept."""
    stripped = _tidy(strip_url_prefix(value, _GND_PREFIXES))
    return f"{stripped[:-1]}X" if stripped.endswith("x") else stripped


def normalize_viaf(value: str) -> str:
    """Return the bare VIAF cluster number without leading zeros (``54153165``)."""
    stripped = _tidy(strip_url_prefix(value, _VIAF_PREFIXES))
    return str(int(stripped)) if _is_ascii_digits(stripped) else stripped


__all__ = [
    "is_doi",
    "is_lei",
    "is_raid",
    "normalize_arxiv",
    "normalize_doi",
    "normalize_gnd",
    "normalize_isbn",
    "normalize_isni",
    "normalize_issn",
    "normalize_lei",
    "normalize_orcid",
    "normalize_pmcid",
    "normalize_pmid",
    "normalize_ror",
    "normalize_viaf",
    "normalize_wikidata_qid",
    "strip_url_prefix",
]

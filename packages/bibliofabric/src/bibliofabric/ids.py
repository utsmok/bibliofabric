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
    "https://www.doi.org/",
    "http://www.doi.org/",
    "doi.org/",
    "dx.doi.org/",
    "www.doi.org/",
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

#: Prose punctuation that citation strings trail DOIs with ("10.1234/abc;").
_DOI_TRAILING_PUNCT = ".,;)"

#: A bare RAiD handle path (ISO 23527): a dotted digit prefix, a slash, and a
#: suffix of letters, digits, dots, underscores, and hyphens.
_RAID_PATTERN = re.compile(r"\d+(?:\.\d+)+/[A-Za-z0-9][A-Za-z0-9._-]*")

#: The NAAN alphabet of the ARK spec: digits and consonants without ``l``.
_ARK_NAAN_CHARS = "bcdfghjkmnpqrstvwxz0123456789"

#: A normalized ARK: the ``ark:`` label, a betanumeric NAAN, a slash, and a
#: Name of ARK characters (letters, digits, ``=~*+@_$``, and the reserved
#: ``% . /``).
_ARK_PATTERN = re.compile(rf"ark:[{_ARK_NAAN_CHARS}]+/[A-Za-z0-9=~*+@_$%./]+")

#: The ARK label, matched case-insensitively inside a received value.
_ARK_LABEL_PATTERN = re.compile(r"ark:", re.IGNORECASE)

#: Base URLs that serve a bare SWHID as their whole path.
_SWHID_PREFIXES = (
    "https://archive.softwareheritage.org/",
    "http://archive.softwareheritage.org/",
)

#: A core SWHID: ``swh``, scheme version ``1``, one of the five object types,
#: and the 40 hex digits of the object id.
_SWHID_PATTERN = re.compile(r"swh:1:(?:cnt|dir|rel|rev|snp):[0-9a-f]{40}")

#: A ``lines`` or ``bytes`` qualifier value: one number or a ``first-last`` range.
_SWHID_LINES_PATTERN = re.compile(r"\d+(?:-\d+)?")

#: Fragment qualifier keys of a full SWHID (SWHID v1).
_SWHID_FRAGMENT_KEYS = frozenset({"lines", "bytes"})

#: A ``visit`` qualifier value: a snapshot SWHID.
_SWHID_SNAPSHOT_PATTERN = re.compile(r"swh:1:snp:[0-9a-f]{40}")

#: An ``anchor`` qualifier value: a directory, revision, release, or snapshot SWHID.
_SWHID_ANCHOR_PATTERN = re.compile(r"swh:1:(?:dir|rel|rev|snp):[0-9a-f]{40}")

#: Object types of a core SWHID (SWHID v1).
SWHID_TYPES = frozenset({"cnt", "dir", "rel", "rev", "snp"})

#: Tokens of an SPDX license expression: parentheses or whitespace-free words.
_SPDX_TOKEN_PATTERN = re.compile(r"\(|\)|[^\s()]+")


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


def _ark_label_index(value: str) -> int:
    """Return the start of the first ``ark:`` label, ``-1`` without one.

    The label counts when it opens the value or follows the ``/`` or ``=``
    of a resolver URL, so the ``ark:`` inside ``shark:`` does not count.
    """
    match = _ARK_LABEL_PATTERN.search(value)
    while match:
        if match.start() == 0 or value[match.start() - 1] in "/=":
            return match.start()
        match = _ARK_LABEL_PATTERN.search(value, match.start() + 1)
    return -1


def _ark_uppercase_escapes(value: str) -> str:
    """Uppercase the two characters after every ``%``, as the ARK spec says."""
    out = []
    index = 0
    while index < len(value):
        char = value[index]
        if char == "%":
            out.append(char)
            out.extend(value[index + 1 : index + 3].upper())
            index += 3
        else:
            out.append(char)
            index += 1
    return "".join(out)


def _collapse_ark_structural(value: str) -> str:
    """Collapse runs of the ARK structural characters ``/`` and ``.``."""
    for pair in ("//", "./", "/.", ".."):
        while pair in value:
            value = value.replace(pair, pair[0])
    return value


def _is_ark_naan(value: str) -> bool:
    """Whether ``value`` is a non-empty NAAN of betanumeric characters."""
    return bool(value) and all(char.lower() in _ARK_NAAN_CHARS for char in value)


def _are_valid_swhid_qualifiers(qualifiers: str, core: str) -> bool:
    """Whether every ``;key=value`` segment is one of the six qualifiers.

    Each qualifier appears at most once, ``visit`` points at a snapshot,
    ``anchor`` points at a directory, revision, release, or snapshot, and
    the fragment qualifiers ``lines`` and ``bytes`` are only valid on a
    content, with at most one of them present.
    """
    seen: set[str] = set()
    fragments = 0
    object_type = core.split(":")[2]
    for segment in qualifiers.split(";"):
        key, eq, qualifier_value = segment.partition("=")
        if not eq or not qualifier_value or key in seen:
            return False
        seen.add(key)
        if key == "visit":
            if not _SWHID_SNAPSHOT_PATTERN.fullmatch(qualifier_value):
                return False
        elif key == "anchor":
            if not _SWHID_ANCHOR_PATTERN.fullmatch(qualifier_value):
                return False
        elif key == "path":
            if not qualifier_value.startswith("/"):
                return False
        elif key in _SWHID_FRAGMENT_KEYS:
            if object_type != "cnt" or not _SWHID_LINES_PATTERN.fullmatch(
                qualifier_value
            ):
                return False
            fragments += 1
        elif key != "origin":
            return False
    return fragments <= 1


def _is_spdx_atom(token: str) -> bool:
    """Whether a token is one SPDX id: a listed id or a ``LicenseRef-`` id.

    An id is ASCII letters, digits, dots, and hyphens with at least one
    letter, so ``MIT``, ``0BSD``, and ``Apache-2.0`` pass and ``123`` fails.
    The ``AND``, ``OR``, and ``WITH`` keywords are operators, never ids.
    """
    if token.upper() in ("AND", "OR", "WITH"):
        return False
    if token.startswith("LicenseRef-"):
        token = token.removeprefix("LicenseRef-")
    core = token.removesuffix("+")
    return (
        bool(core)
        and any(char.isalpha() for char in core)
        and all(char.isascii() and (char.isalnum() or char in ".-") for char in core)
    )


def _spdx_term(tokens: list[str], start: int) -> int | None:
    """Parse one id or parenthesized group with its optional ``WITH`` tail.

    Returns the index after the term, or ``None`` on a syntax error.
    """
    if start >= len(tokens):
        return None
    token = tokens[start]
    if token == "(":
        after = _spdx_expression(tokens, start + 1)
        if after is None or after >= len(tokens) or tokens[after] != ")":
            return None
        after += 1
    else:
        if not _is_spdx_atom(token):
            return None
        after = start + 1
    if after < len(tokens) and tokens[after].upper() == "WITH":
        if after + 1 >= len(tokens) or not _is_spdx_atom(tokens[after + 1]):
            return None
        after += 2
    return after


def _spdx_expression(tokens: list[str], start: int) -> int | None:
    """Parse ``term (AND term | OR term)*``; return the stop index or ``None``."""
    after = _spdx_term(tokens, start)
    while after is not None and after < len(tokens):
        operator = tokens[after].upper()
        if operator not in ("AND", "OR"):
            break
        after = _spdx_term(tokens, after + 1)
    return after


def strip_url_prefix(value: str, prefixes: Iterable[str]) -> str:
    """Remove the first matching prefix (case-insensitive) and trim whitespace."""
    stripped = value.strip()
    for prefix in prefixes:
        if stripped.lower().startswith(prefix.lower()):
            return stripped[len(prefix) :].strip()
    return stripped


def _with_trailing_punct_dropped(value: str) -> str:
    """Drop prose punctuation from the tail of a DOI value.

    Citation strings often trail a DOI with sentence punctuation
    (``10.1234/abc.`` or ``10.1234/abc);``). The tail is peeled one
    character at a time, and only when what remains matches the DOI shape
    is the peeled value returned. A ``)`` that closes a parenthesis inside
    the name stays: legacy names embed ``(SICI)`` and some end in a
    balanced ``(YYYY)``.
    """
    candidate = value
    while candidate and candidate[-1] in _DOI_TRAILING_PUNCT:
        if candidate[-1] == ")" and candidate.count("(") >= candidate.count(")"):
            break
        candidate = candidate[:-1]
    return candidate if _DOI_PATTERN.match(candidate) else value


def normalize_doi(value: str) -> str:
    """Return the bare DOI, lowercased: DOI names are case-insensitive.

    A trailing ``#fragment`` or ``?query`` is stripped whether or not the
    value carried a resolver URL prefix. A resolver URL without its scheme
    (``doi.org/10.1234/abc``) is accepted, and prose punctuation at the
    tail is peeled as far as the value stays a valid DOI name.
    """
    stripped = _tidy(strip_url_prefix(value.strip(), _DOI_PREFIXES))
    return _with_trailing_punct_dropped(stripped).lower()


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


def normalize_ark(value: str) -> str:
    """Return the ARK in the normalized ``ark:NAAN/Name`` form (``ark:13030/tf5p30086k``).

    Accepts the ``ark:/`` spelling, ``n2t.net`` and ``arks.org`` resolver
    URLs, and any URL whose path carries the ARK after a slash. Per the ARK
    normalization rules: hyphens disappear, the label and the NAAN are
    lowercased, ``%``-escape pairs are uppercased, runs of ``/`` and ``.``
    collapse, a trailing ``/`` or ``.`` disappears, and the Name keeps its
    case, because ARK names are case-sensitive.
    """
    stripped = _tidy(value.strip())
    index = _ark_label_index(stripped)
    if index == -1:
        return stripped
    candidate = stripped[index + len("ark:") :]
    candidate = candidate.removeprefix("/")
    candidate = candidate.replace("-", "")
    candidate = _ark_uppercase_escapes(candidate)
    naan, _, name = candidate.partition("/")
    if not _is_ark_naan(naan) or not name:
        return stripped
    naan, _, name = _collapse_ark_structural(f"{naan}/{name}").partition("/")
    name = name.rstrip("/.")
    if not name:
        return stripped
    return f"ark:{naan.lower()}/{name}"


def is_ark(value: str) -> bool:
    """Whether the value is a well-formed ARK (``ark:NAAN/Name``).

    A well-formed ARK has a betanumeric NAAN, a slash, and a Name of ARK
    characters with at least one non-structural character; resolver URLs and
    the ``ark:/`` spelling normalize first.
    """
    normalized = normalize_ark(value)
    if not _ARK_PATTERN.fullmatch(normalized):
        return False
    name = normalized.partition("/")[2]
    return any(char not in "/." for char in name)


def normalize_swhid(value: str) -> str:
    """Return the SWHID with its core part lowercased (``swh:1:cnt:...``).

    Accepts ``archive.softwareheritage.org`` URLs in either scheme; the
    ``#fragment`` and ``?query`` of such a URL disappear with the core part.
    Qualifiers are preserved: origin URLs and paths are case-sensitive, so
    only the ``swh:1:<type>:<hash>`` part is lowercased.
    """
    stripped = strip_url_prefix(value.strip(), _SWHID_PREFIXES)
    core, has_qualifiers, qualifiers = stripped.partition(";")
    core = _tidy(core).lower()
    if not has_qualifiers:
        return core
    return f"{core};{';'.join(part.strip() for part in qualifiers.split(';'))}"


def is_swhid(value: str) -> bool:
    """Whether the value is a valid SWHID (SWHID v1).

    A valid SWHID has a core ``swh:1:<type>:<hash>`` with 40 lowercase hex
    digits and optional ``;key=value`` qualifiers whose keys are ``origin``,
    ``visit``, ``anchor``, ``path``, ``lines``, and ``bytes``. Each qualifier
    appears at most once, ``visit`` points at a snapshot, ``anchor`` points
    at a directory, revision, release, or snapshot, and the fragment
    qualifiers ``lines`` and ``bytes`` are only valid on a content, with at
    most one of them present.
    """
    normalized = normalize_swhid(value)
    core, has_qualifiers, qualifiers = normalized.partition(";")
    if not _SWHID_PATTERN.fullmatch(core):
        return False
    return not has_qualifiers or _are_valid_swhid_qualifiers(qualifiers, core)


def normalize_spdx(value: str) -> str:
    """Return the SPDX expression with ``AND``, ``OR``, and ``WITH`` uppercased.

    Whitespace between tokens collapses to single spaces and parentheses hug
    their terms (``(MIT OR Apache-2.0)``). License ids keep their case:
    checking their spelling against the SPDX license list would need the full
    list (about 700 entries), which this module does not ship, so only the
    expression structure is validated and normalized.
    """
    stripped = value.strip()
    tokens = _SPDX_TOKEN_PATTERN.findall(stripped)
    if _spdx_expression(tokens, 0) != len(tokens):
        return stripped
    out = ""
    for raw_token in tokens:
        operator = raw_token.upper()
        token = operator if operator in ("AND", "OR", "WITH") else raw_token
        if token == "(":
            out += " (" if out else "("
        elif token == ")":
            out += ")"
        else:
            out += token if not out or out.endswith("(") else f" {token}"
    return out


def is_spdx(value: str) -> bool:
    """Whether the value is a structurally valid SPDX license expression.

    A valid expression is ids (``MIT``, ``LicenseRef-...``, a trailing ``+``)
    joined by ``AND`` and ``OR``, with optional ``WITH`` exception ids and
    balanced parentheses. Ids are not checked against the SPDX license list.
    """
    tokens = _SPDX_TOKEN_PATTERN.findall(value)
    return _spdx_expression(tokens, 0) == len(tokens)


__all__ = [
    "SWHID_TYPES",
    "is_ark",
    "is_doi",
    "is_lei",
    "is_raid",
    "is_spdx",
    "is_swhid",
    "normalize_ark",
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
    "normalize_raid",
    "normalize_ror",
    "normalize_spdx",
    "normalize_swhid",
    "normalize_viaf",
    "normalize_wikidata_qid",
    "strip_url_prefix",
]

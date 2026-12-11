"""Identifier parsing and validation for OpenCitations.

OpenCitations packs several identifiers into one space-separated string
(``citing`` and ``cited`` of the Index API, ``id`` of the Meta API) and
requires prefixed identifiers (``doi:...``, ``omid:br/...``) in path
parameters. The helpers here split those strings into typed identifiers
and validate and percent-encode path identifiers before a request is sent.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from urllib.parse import quote

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.ids import (
    is_doi,
    normalize_doi,
    normalize_issn as bare_issn,
    normalize_orcid,
)

from .dialect import (
    INDEX_ID_SCHEMES,
    META_API_PATH,
    META_ID_SCHEMES,
    META_MAX_PATH_CHARS,
    MULTI_ID_SEPARATOR,
    PERSON_ID_SCHEMES,
)

#: Shape of a single Open Citation Identifier value, ``first-second``.
_OCI_SHAPE = re.compile(r"[0-9]+-[0-9]+")

#: Shape of a bare ORCID iD as :func:`bibliofabric.ids.normalize_orcid` returns it.
_ORCID_SHAPE = re.compile(r"\d{4}-\d{4}-\d{4}-\d{3}[0-9X]")

#: Shape of a bare, already hyphenated ISSN. A run of eight digits without
#: the hyphens is not recognized, because it is indistinguishable from a
#: bare PubMed id.
_ISSN_SHAPE = re.compile(r"\d{4}-\d{3}[0-9X]")

#: The first character that cuts a URL path short (a fragment ``#`` or a
#: query ``?``). A bare DOI suffix may carry either; OpenCitations ids
#: keep it verbatim where the core DOI helpers would cut it off.
_PATH_CUT = re.compile(r"[#?]")


def _bare_doi(identifier: str) -> str:
    """Normalize a DOI value into the form OpenCitations ids use.

    A resolver URL (``https://doi.org/10.1234/abc#tab-summary``) goes
    through the core :func:`bibliofabric.ids.normalize_doi`, which strips
    the prefix and the fragment or query. A bare value with a ``#`` or
    ``?`` suffix keeps the suffix (lowercased, like the DOI itself): these
    ids travel to the OpenCitations API, not to the doi.org resolver, so
    the suffix is data here — and no prose-punctuation peeling runs on the
    slice before it, because that punctuation belongs to the name.
    """
    text = identifier.strip()
    if text[:4].lower() in ("http", "doi:", "doi.") or "doi.org/" in text.lower():
        return normalize_doi(text)
    cut = _PATH_CUT.search(text)
    if cut is None:
        return normalize_doi(text)
    return (text[: cut.start()] + text[cut.start() :]).lower()


@dataclass(frozen=True, slots=True)
class ParsedIdentifier:
    """One prefixed identifier of an OpenCitations record.

    ``scheme`` is the lowercase prefix (``doi``, ``omid``, ``pmid``,
    ``openalex``, ``issn``, ``isbn``, ``pmcid``, or ``orcid``) and
    ``value`` the identifier without the prefix (an OMID keeps its
    ``br/`` or ``ra/`` part, as in ``br/06120344846``).
    """

    scheme: str
    value: str

    def __str__(self) -> str:
        return f"{self.scheme}:{self.value}"


def parse_identifiers(text: str) -> list[ParsedIdentifier]:
    """Split a space-separated identifier string into typed identifiers.

    ``"omid:br/06120344846 doi:10.1038/nature12373"`` becomes two
    :class:`ParsedIdentifier` entries. Raises :class:`ConfigurationError`
    when a part carries no ``scheme:`` prefix, because every identifier
    OpenCitations returns is prefixed and a bare part would hide an
    upstream format change.
    """
    identifiers: list[ParsedIdentifier] = []
    for part in text.split():
        scheme, separator, value = part.partition(":")
        if not separator or not scheme or not value:
            raise ConfigurationError(
                f"OpenCitations identifier {part!r} in {text!r} carries no "
                "'scheme:value' prefix."
            )
        identifiers.append(ParsedIdentifier(scheme.lower(), value))
    return identifiers


def _recognize_bare(identifier: str, schemes: frozenset[str]) -> str | None:
    """Return the ``scheme:value`` form of a bare identifier, or ``None``.

    Called only for values that do not already carry an accepted
    ``scheme:`` prefix. A DOI may be bare (``10.1038/nature12373``) or
    wrapped in a resolver URL (``https://doi.org/10.1038/nature12373``);
    an ORCID iD may be bare or wrapped in an orcid.org URL; an ISSN must
    already carry its hyphens. Only these three forms are recognized, and
    only when ``schemes`` accepts the scheme; a bare ``pmid`` or
    ``openalex`` id stays rejected, because digits or a ``W``-number alone
    do not say which scheme they belong to.
    """
    if "doi" in schemes and is_doi(identifier):
        return f"doi:{_bare_doi(identifier)}"
    if "orcid" in schemes:
        orcid = normalize_orcid(identifier)
        if _ORCID_SHAPE.fullmatch(orcid):
            return f"orcid:{orcid}"
    if "issn" in schemes and _ISSN_SHAPE.fullmatch(identifier):
        return f"issn:{bare_issn(identifier)}"
    return None


def _require_prefixed(value: str, *, schemes: frozenset[str], usage: str) -> str:
    """Return ``value`` as a percent-encoded ``scheme:value`` path segment.

    The identifier travels in the URL path, so characters with a syntactic
    meaning are encoded; a DOI that contains ``#`` or ``?`` would otherwise
    cut the path short. A value that already carries an accepted scheme is
    taken as written. A bare DOI, ORCID iD, or hyphenated ISSN the scheme
    set accepts is prefixed first (see :func:`_recognize_bare`). Raises
    :class:`ConfigurationError` for blanks, whitespace, and a scheme the
    operation rejects.
    """
    identifier = value.strip()
    if not identifier:
        raise ConfigurationError(f"OpenCitations {usage} must be non-empty.")
    if any(character.isspace() for character in identifier):
        raise ConfigurationError(
            f"OpenCitations {usage} must not contain whitespace, got {value!r}."
        )
    scheme, separator, id_value = identifier.partition(":")
    if separator and id_value and scheme.lower() in schemes:
        # The scheme prefix and the identifier keep their separators (``:``
        # and ``/``) because the routes are written for them, as in
        # ``/citations/doi:10.1038/nature12373`` and ``/author/omid:ra/0601``.
        return quote(f"{scheme.lower()}:{id_value}", safe="/:")
    bare = _recognize_bare(identifier, schemes)
    if bare is not None:
        return quote(bare, safe="/:")
    if not separator or not scheme or not id_value:
        raise ConfigurationError(
            f"OpenCitations {usage} must be prefixed as 'scheme:value' "
            f"(for example 'doi:10.1038/nature12373'); a bare DOI, ORCID iD, "
            f"or ISSN is accepted and prefixed, got {value!r}."
        )
    accepted = ", ".join(sorted(schemes))
    raise ConfigurationError(
        f"OpenCitations {usage} uses unsupported scheme {scheme!r}; "
        f"accepted schemes are: {accepted}. The API answers 400 for "
        f"other schemes, including bare ids of those schemes."
    )


def _is_one_identifier(part: str, schemes: frozenset[str]) -> bool:
    """Whether ``part`` stands for one identifier: a ``scheme:value`` pair,
    or a bare DOI, ORCID iD, or ISSN the scheme set accepts."""
    if _recognize_bare(part, schemes) is not None:
        return True
    scheme, separator, value = part.partition(":")
    return bool(separator and scheme and value)


def normalize_index_id(value: str) -> str:
    """Validate one Index API identifier for the URL path.

    Accepts the schemes the Index API documents (``omid``, ``doi``,
    ``pmid``, ``issn``, ``isbn``) and returns the identifier percent-encoded.
    A bare DOI or resolver URL (``10.1038/nature12373``,
    ``https://doi.org/10.1038/nature12373``) gains its ``doi:`` prefix; a
    bare ISSN gains ``issn:``. Raises :class:`ConfigurationError` for
    anything else, which the API would answer with 400.
    """
    return _require_prefixed(value, schemes=INDEX_ID_SCHEMES, usage="index id")


def meta_id_parts(value: str | Sequence[str]) -> list[str]:
    """Return the validated, percent-encoded parts of a meta id request.

    One identifier or a list of them; a string is split on the ``__``
    separator only where every part is one identifier (a ``scheme:value``
    pair or a bare DOI), so a single DOI whose suffix carries ``__`` stays
    one identifier. Each part must use a scheme the Meta ``/metadata``
    operation documents. Raises :class:`ConfigurationError` otherwise.
    """
    parts = value.split(MULTI_ID_SEPARATOR) if isinstance(value, str) else list(value)
    if not parts:
        raise ConfigurationError("OpenCitations meta ids must be non-empty.")
    if isinstance(value, str) and not all(
        _is_one_identifier(part, META_ID_SCHEMES) for part in parts
    ):
        parts = [value]
    return [
        _require_prefixed(part, schemes=META_ID_SCHEMES, usage="meta id")
        for part in parts
    ]


def meta_id_chunks(value: str | Sequence[str]) -> list[str]:
    """Group validated meta ids into ``__``-joined request path bodies.

    A chunk holds as many identifiers as fit under
    :data:`~bibliofabric.opencitations.dialect.META_MAX_PATH_CHARS`
    characters, so a list of thousands of ids travels as several requests
    instead of one enormous URL. The order of the parts decides the order
    of the chunks.
    """
    parts = meta_id_parts(value)
    budget = META_MAX_PATH_CHARS - len(META_API_PATH) - len("/metadata/")
    chunks: list[str] = []
    current: list[str] = []
    length = 0
    for part in parts:
        size = len(part) + len(MULTI_ID_SEPARATOR)
        if current and length + size > budget:
            chunks.append(MULTI_ID_SEPARATOR.join(current))
            current, length = [], 0
        current.append(part)
        length += size
    if current:
        chunks.append(MULTI_ID_SEPARATOR.join(current))
    return chunks


def normalize_meta_ids(value: str | Sequence[str]) -> str:
    """Validate Meta identifiers and join them with the ``__`` separator.

    Accepts one identifier or a list of them; see :func:`meta_id_parts`
    for the accepted shapes. The answer is one ``__``-joined,
    percent-encoded path segment.
    """
    return MULTI_ID_SEPARATOR.join(meta_id_parts(value))


def normalize_person_id(value: str) -> str:
    """Validate a Meta person identifier (``orcid:...`` or ``omid:ra/...``).

    A bare ORCID iD or an orcid.org URL (``0000-0002-1825-0097``,
    ``https://orcid.org/0000-0002-1825-0097``) gains its ``orcid:`` prefix.
    Raises :class:`ConfigurationError` for any other scheme.
    """
    return _require_prefixed(value, schemes=PERSON_ID_SCHEMES, usage="person id")


def normalize_issn(value: str) -> str:
    """Validate that ``value`` is an ``issn:`` id, as the venue count route needs.

    A bare ISSN (``0138-9130``) gains its ``issn:`` prefix.
    """
    return _require_prefixed(value, schemes=frozenset({"issn"}), usage="venue id")


def normalize_oci(value: str) -> str:
    """Normalize an Open Citation Identifier to its ``first-second`` form.

    The ``oci:`` prefix is optional on input and is never sent, because the
    Index ``/citation/{oci}`` operation expects the bare numbers. Raises
    :class:`ConfigurationError` for any other shape.
    """
    identifier = value.strip()
    if identifier.lower().startswith("oci:"):
        identifier = identifier[4:]
    if not _OCI_SHAPE.fullmatch(identifier):
        raise ConfigurationError(
            f"OpenCitations oci must look like '1-8' or 'oci:1-8' "
            f"(two numbers separated by a dash), got {value!r}."
        )
    return identifier


__all__ = [
    "ParsedIdentifier",
    "meta_id_chunks",
    "meta_id_parts",
    "normalize_index_id",
    "normalize_issn",
    "normalize_meta_ids",
    "normalize_oci",
    "normalize_person_id",
    "parse_identifiers",
]

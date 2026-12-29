"""Normalization of Figshare identifiers found in the wild.

Figshare ids are integers (article ``35160265``, collection ``8875204``).
DOIs and page URLs spell the same ids in longer forms:
``10.6084/m9.figshare.35160265`` for articles,
``10.6084/m9.figshare.c.8875204`` for collections, and
``https://figshare.com/articles/<title>/<id>`` pages. An institutional
portal registers its own DOI prefix (``10.25387/g3.8230757`` is item
``8230757`` of one), and the public API serves the item by that id alone.
:func:`normalize_id` reduces any of them to the bare id the API paths
expect. It covers articles, collections, and projects alike; the caller's
route decides which id kind the value must carry. A portal DOI is a guess
until the item names the DOI back: :func:`doi_of` hands that DOI to the
caller for the check.

An installation on Figshare's platform can also address items by UUID.
4TU.ResearchData does: its DOIs are ``10.4121/<uuid>`` and its list routes
leave ``id`` null (measured on 2026-12-29), so a DOI or a bare UUID yields
that UUID. Its older DOIs (``10.4121/uuid:<uuid>``) name another UUID, and
:func:`normalize_id` refuses them; the articles resource resolves those
through a DOI lookup.
"""

import re
from urllib.parse import urlsplit

from bibliofabric.exceptions import ConfigurationError

_FIGSHARE_HOSTS = frozenset({"figshare.com", "www.figshare.com"})
_DOI_HOSTS = frozenset({"doi.org", "www.doi.org"})
_DOI_PREFIX = "10.6084/m9.figshare."

#: A DOI: a registrant prefix, a slash, and anything without whitespace.
_DOI = re.compile(r"^\d{2,9}\.\d{4,9}/\S+$", re.IGNORECASE)
#: The item id at the end of a portal DOI, behind a dot or a slash.
_TRAILING_ID = re.compile(r"[./](\d{5,})$")
#: An item id that is a UUID, as on 4TU.ResearchData.
_UUID = re.compile(r"^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$", re.IGNORECASE)
_VERSION_SUFFIX = re.compile(r"\.v\d+$", re.IGNORECASE)


def doi_of(value: str | int) -> str | None:
    """Return the DOI behind ``value``, or ``None`` when it holds no DOI.

    The DOI is lower cased and loses its version suffix, so that
    ``10.25387/g3.8230757`` and ``10.25387/g3.8230757.v1`` compare equal.
    """
    text = str(value).strip()
    if "://" in text:
        parts = urlsplit(text)
        if parts.hostname not in _DOI_HOSTS:
            return None
        text = parts.path.strip("/")
    text = _VERSION_SUFFIX.sub("", text)
    return text.lower() if _DOI.match(text) else None


def is_figshare_doi(doi: str) -> bool:
    """Return whether ``doi`` carries the Figshare prefix, not a portal's."""
    return doi.startswith(_DOI_PREFIX)


def _digits_suffix(text: str, value: str | int, separator: str) -> str:
    """Return the digits behind ``separator``, or raise."""
    candidate = text[len(separator) :].split("/", 1)[0]
    candidate = re.sub(r"\.v\d+$", "", candidate, flags=re.IGNORECASE)
    if not candidate.isdigit():
        raise ConfigurationError(
            f"{value!r} is not a Figshare DOI (expected "
            f"{_DOI_PREFIX}{separator}<digits>)."
        )
    return candidate


def normalize_id(value: str | int) -> str:
    """Return the id the API paths expect behind ``value``.

    Accepts the bare id (``35160265``), a Figshare DOI
    (``10.6084/m9.figshare.35160265`` and the ``c.`` spelling of collection
    DOIs), the DOI of an institutional portal (``10.25387/g3.8230757``), a
    ``doi.org`` URL of any of them, and a ``figshare.com`` page URL whose
    last path segment carries the id
    (``https://figshare.com/articles/dataset/Phoenix/35160265``). A portal
    DOI yields its last group of five or more digits, which is right only
    when the item names the DOI back: compare ``article.doi`` after the
    fetch. A DOI whose last segment is a UUID, and a bare UUID, yield that
    UUID in lower case, as the installations that address items by UUID
    expect. A value that resolves to neither raises
    :class:`ConfigurationError`.
    """
    text = str(value).strip()
    if "://" in text:
        parts = urlsplit(text)
        if parts.hostname in _DOI_HOSTS:
            text = parts.path.strip("/")
        elif parts.hostname in _FIGSHARE_HOSTS:
            segments = [segment for segment in parts.path.split("/") if segment]
            if not segments or not segments[-1].isdigit():
                raise ConfigurationError(
                    f"Cannot read a Figshare id from the path {parts.path!r}; "
                    "the id must be the last path segment."
                )
            text = (
                segments[-2]
                if len(segments) > 1 and segments[-2].isdigit()
                else segments[-1]
            )
        else:
            raise ConfigurationError(
                f"Cannot read a Figshare id from {value!r}; pass the numeric "
                "id, a 10.6084/m9.figshare DOI, a doi.org URL of one, or a "
                "figshare.com page URL."
            )
    doi = doi_of(text)
    if doi is not None:
        if is_figshare_doi(doi):
            rest = doi[len(_DOI_PREFIX) :]
            return (
                _digits_suffix(rest, value, "c.")
                if rest.startswith("c.")
                else _digits_suffix(rest, value, "")
            )
        last = doi.rsplit("/", 1)[-1]
        if _UUID.match(last):
            return last
        trailing = _TRAILING_ID.search(doi)
        if trailing:
            return trailing.group(1)
        raise ConfigurationError(
            f"{value!r} is not a Figshare DOI (expected {_DOI_PREFIX}<digits>, "
            "or a portal DOI whose last segment carries the item id)."
        )
    if _UUID.match(text):
        return text.lower()
    if not text.isdigit():
        raise ConfigurationError(f"{value!r} is not a Figshare id.")
    return text


__all__ = ["doi_of", "is_figshare_doi", "normalize_id"]

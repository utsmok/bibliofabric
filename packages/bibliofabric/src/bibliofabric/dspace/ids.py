"""Handles of DSpace 7 installations and the URL spellings that carry them.

Ported from fetchpdf's ``supplement_dspace.py`` (``dspace_handle``), which
read the handle out of the landing page URL that OpenAlex gives out.
"""

import re
from urllib.parse import urlparse

from bibliofabric import is_doi
from bibliofabric.exceptions import ConfigurationError

from .parsing import normalize_doi

HARVARD_DASH_BASE_URL = "https://dash.harvard.edu"
"""The installation behind the ``nrs.harvard.edu`` purls of Harvard DASH."""

#: Harvard's purl carries the item id with no handle prefix at all:
#: nrs.harvard.edu/urn-3:HUL.InstRepos:10976353. The DASH handle is always
#: ``1/<that id>``, and the purl host is not the repository, so both have
#: to be mapped rather than parsed out of the URL.
_HARVARD_PURL_RE = re.compile(r"urn-3:HUL\.InstRepos:(\d+)", re.IGNORECASE)

#: A handle has a dotted prefix (``1721.1/12345``) or a numeric one
#: (``1/12345``). It appears as ``hdl:<handle>``, after ``hdl.handle.net/``
#: or ``/handle/`` in a URL, or bare. A DOI has the same shape, so callers
#: rule DOIs out first.
_HANDLE_RE = re.compile(
    r"(?:^|hdl:|/handle/|hdl\.handle\.net/)([\d.]+/[\w-]+(?:\.[\w-]+)*)"
)


def _dash_purl_of(text: str) -> str | None:
    """Return the DASH handle behind a Harvard purl in ``text``, or ``None``."""
    purl = _HARVARD_PURL_RE.search(text)
    return f"1/{purl.group(1)}" if purl else None


def _handle_of(text: str) -> str | None:
    """Return the handle behind ``text``, or ``None`` when it carries none.

    A DOI is not a handle, though ``10.1038/nplants`` parses like one.
    """
    dash = _dash_purl_of(text)
    if dash is not None:
        return dash
    if is_doi(normalize_doi(text)):
        return None
    match = _HANDLE_RE.search(text)
    return match.group(1) if match else None


def split_handle(value: str, *, base_url: str | None = None) -> tuple[str, str]:
    """Return the installation and the handle behind ``value``.

    ``value`` is a Harvard DASH purl (``nrs.harvard.edu/urn-3:HUL.InstRepos:
    <id>``, mapped to ``https://dash.harvard.edu`` and ``1/<id>``), a
    landing page URL of an installation (``{base}/handle/<handle>``, read
    for both the installation and the handle), an ``hdl.handle.net/<handle>``
    URL, an ``hdl:<handle>`` value, or a bare handle. The last three spellings
    name no installation, so they take ``base_url``.

    Raises:
        ConfigurationError: ``value`` carries no handle, or it carries one
            and ``base_url`` is missing.
    """
    text = value.strip()
    dash = _dash_purl_of(text)
    if dash is not None:
        return HARVARD_DASH_BASE_URL, dash
    handle = _handle_of(text)
    if handle is None:
        raise ConfigurationError(f"{value!r} carries no DSpace handle.")
    if "/handle/" in text and text.startswith(("http://", "https://")):
        parsed = urlparse(text)
        path = parsed.path[: parsed.path.index("/handle/")]
        return f"{parsed.scheme}://{parsed.netloc}{path}".rstrip("/"), handle
    if base_url is None:
        raise ConfigurationError(
            f"{value!r} names no installation; pass base_url (DSPACE_BASE_URL) "
            "for a bare handle or an hdl.handle.net URL."
        )
    return base_url.rstrip("/"), handle


def pid_identifier(value: str) -> str:
    """Return the ``id`` the ``pid/find`` route takes for ``value``.

    A handle in any spelling :func:`split_handle` reads becomes
    ``hdl:<handle>``; a DOI (bare, ``doi:``, or a ``doi.org`` URL) stays a
    bare lower-case DOI. Only installations that register their DOIs as
    persistent identifiers answer the DOI form.

    Raises:
        ConfigurationError: ``value`` is neither a DSpace handle nor a DOI.
    """
    text = value.strip()
    handle = _handle_of(text)
    if handle is not None:
        return f"hdl:{handle}"
    doi = normalize_doi(text)
    if is_doi(doi):
        return doi
    raise ConfigurationError(f"{value!r} is neither a DSpace handle nor a DOI.")


__all__ = ["HARVARD_DASH_BASE_URL", "pid_identifier", "split_handle"]

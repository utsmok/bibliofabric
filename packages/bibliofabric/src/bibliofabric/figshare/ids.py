"""Normalization of Figshare identifiers found in the wild.

Figshare ids are integers (article ``35160265``, collection ``8875204``).
DOIs and page URLs spell the same ids in longer forms:
``10.6084/m9.figshare.35160265`` for articles,
``10.6084/m9.figshare.c.8875204`` for collections, and
``https://figshare.com/articles/<title>/<id>`` pages.
:func:`normalize_id` reduces any of them to the bare digits the API paths
expect. It covers articles, collections, and projects alike; the caller's
route decides which id kind the value must carry.
"""

import re
from urllib.parse import urlsplit

from bibliofabric.exceptions import ConfigurationError

_FIGSHARE_HOSTS = frozenset({"figshare.com", "www.figshare.com"})
_DOI_HOSTS = frozenset({"doi.org", "www.doi.org"})
_DOI_PREFIX = "10.6084/m9.figshare."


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
    """Return the bare numeric Figshare id behind ``value``.

    Accepts the bare id (``35160265``), a Figshare DOI
    (``10.6084/m9.figshare.35160265`` and the ``c.`` spelling of
    collection DOIs), a ``doi.org`` URL of such a DOI, and a
    ``figshare.com`` page URL whose last path segment carries the id
    (``https://figshare.com/articles/dataset/Phoenix/35160265``). A value
    that does not resolve to digits raises :class:`ConfigurationError`.
    """
    text = str(value).strip()
    if "://" in text:
        parts = urlsplit(text)
        if parts.hostname in _DOI_HOSTS:
            path = parts.path.strip("/")
            if not path.lower().startswith(_DOI_PREFIX):
                raise ConfigurationError(
                    f"Cannot read a Figshare id from the path {parts.path!r}; "
                    f"expected {_DOI_PREFIX}<digits>."
                )
            rest = path[len(_DOI_PREFIX) :]
            text = (
                _digits_suffix(rest, value, "c.")
                if rest.startswith("c.")
                else _digits_suffix(rest, value, "")
            )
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
    elif text.lower().startswith(_DOI_PREFIX):
        rest = text[len(_DOI_PREFIX) :]
        text = (
            _digits_suffix(rest, value, "c.")
            if rest.startswith("c.")
            else _digits_suffix(rest, value, "")
        )
    if not text.isdigit():
        raise ConfigurationError(f"{value!r} is not a numeric Figshare id.")
    return text


__all__ = ["normalize_id"]

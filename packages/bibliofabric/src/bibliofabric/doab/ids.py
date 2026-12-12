"""Normalization of DOAB identifiers found in the wild.

DOAB items carry two ids: the DSpace UUID for the REST item routes and the
handle (``20.500.12854/62823``) that the OAI identifiers, record pages, and
``dc.identifier.uri`` spellings all embed. :func:`normalize_handle` reduces
any handle spelling to the bare value.
"""

from urllib.parse import urlsplit

from bibliofabric.exceptions import ConfigurationError


def normalize_handle(value: str) -> str:
    """Return the bare handle behind ``value``.

    Accepts the bare handle (``20.500.12854/62823``), the record page URL
    (``https://directory.doabooks.org/handle/20.500.12854/62823``), the
    generic handle URL (``https://hdl.handle.net/20.500.12854/62823``),
    and the OAI identifier spelling
    (``oai:directory.doabooks.org:20.500.12854/62823``).
    """
    text = value.strip()
    if "://" in text:
        parts = urlsplit(text)
        path = parts.path
        if "/handle/" in path:
            candidate = path.split("/handle/", 1)[1]
        elif parts.scheme == "https" and parts.netloc == "hdl.handle.net":
            candidate = path.lstrip("/")
        else:
            candidate = ""
    elif text.startswith("oai:"):
        _, host, remainder = text.partition(":")
        candidate = remainder.partition(":")[2] if host else ""
    else:
        candidate = text
    candidate = candidate.strip("/")
    prefix = "20.500."
    if not candidate.startswith(prefix) or "/" not in candidate:
        raise ConfigurationError(
            f"{value!r} is not a DOAB handle (expected {prefix}<prefix>/<id>)."
        )
    return candidate


__all__ = ["normalize_handle"]

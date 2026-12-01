"""Helpers for SWHIDs and object hashes in route paths."""

from urllib.parse import quote

from bibliofabric.exceptions import ConfigurationError

_CORE_SWHID_PARTS = 4
"""Namespace, scheme version, type, and hash of a core SWHID."""


def swhid_path(swhid: str) -> str:
    """Return a SWHID quoted for embedding in a route path.

    Colons and qualifier separators survive raw; the archive API answers both
    the bare form and the qualified form.
    """
    stripped = swhid.strip()
    if not stripped:
        raise ConfigurationError("The SWHID must be a non-empty string.")
    return quote(stripped, safe=":;=")


def object_hash(value: str) -> str:
    """Return the raw hex hash of a SWHID, or the value when it is a bare hash.

    Routes that take a ``sha1_git`` answer the hash form; ``swh:1:rev:<hex>``
    and qualified variants are reduced to ``<hex>`` here.
    """
    stripped = value.strip()
    if not stripped:
        raise ConfigurationError("The object id must be a non-empty string.")
    if stripped.startswith("swh:1:"):
        parts = stripped.split(";")[0].split(":")
        if len(parts) != _CORE_SWHID_PARTS:
            raise ConfigurationError(
                f"Not a core SWHID: {stripped!r}. Expected swh:1:<type>:<hash>."
            )
        return parts[3]
    return stripped


__all__ = ["object_hash", "swhid_path"]

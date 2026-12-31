"""Helpers for SWHIDs and object hashes in route paths."""

from urllib.parse import quote

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.ids import is_swhid, normalize_swhid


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
    """Return the raw hex hash of a SWHID, or a percent-encoded bare hash.

    Routes that take a ``sha1_git`` answer the hash form; ``swh:1:rev:<hex>``
    and qualified variants are reduced to ``<hex>`` here. The shape is
    validated by the core SWHID normalizer, so a malformed SWHID raises.
    Non-SWHID values are percent-encoded to stay within a single path segment.
    """
    stripped = value.strip()
    if not stripped:
        raise ConfigurationError("The object id must be a non-empty string.")
    if stripped in {".", ".."}:
        raise ConfigurationError(f"Invalid object id: {stripped!r}.")
    if stripped.lower().startswith("swh:1:"):
        normalized = normalize_swhid(stripped)
        if not is_swhid(normalized):
            raise ConfigurationError(
                f"Not a core SWHID: {stripped!r}. Expected swh:1:<type>:<hash>."
            )
        return normalized.partition(";")[0].split(":")[3]
    return quote(stripped, safe="")


__all__ = ["object_hash", "swhid_path"]

"""Normalization of Zenodo identifiers found in the wild.

Zenodo record ids are numeric strings (``24378467``), concept ids are the
numeric ids of the version family (``6347574``), and community ids are
slugs (``ror-data``). Records, DOIs, and pages carry longer spellings of the
same ids; :func:`normalize_record_id` and :func:`normalize_community_slug`
reduce any of them to the bare value the API paths expect.
"""

from urllib.parse import urlsplit

from bibliofabric.exceptions import ConfigurationError

_ZENODO_HOSTS = frozenset({"zenodo.org", "www.zenodo.org"})
_DOI_HOSTS = frozenset({"doi.org", "www.doi.org"})
_DOI_PREFIX = "10.5281/zenodo."


def _zenodo_doi_id(text: str, value: str | int) -> str:
    """Return the numeric id of a ``10.5281/zenodo.<id>`` DOI spelling.

    The prefix match is case-insensitive, as DOIs are; everything after
    ``zenodo.`` must be digits, so ``10.5281/zenodo.bogus.123`` raises
    instead of answering ``123``.
    """
    candidate = text.strip()[len(_DOI_PREFIX) :]
    if not candidate.isdigit():
        raise ConfigurationError(
            f"{value!r} is not a Zenodo DOI (expected {_DOI_PREFIX}<digits>)."
        )
    return candidate


def normalize_record_id(value: str | int) -> str:
    """Return the bare numeric record or concept id behind ``value``.

    Accepts the bare id (``24378467``), a DOI (``10.5281/zenodo.24378467``),
    a ``doi.org`` URL of such a DOI (``https://doi.org/10.5281/zenodo.
    24378467``), Zenodo record URLs (``https://zenodo.org/records/
    24378467`` and the ``/api/records/`` and ``/record/`` variants), and a
    Zenodo DOI URL (``https://zenodo.org/doi/10.5281/zenodo.24378467``). A
    value that does not resolve to a numeric id raises
    :class:`ConfigurationError`.
    """
    text = str(value).strip()
    if text.lower().startswith(_DOI_PREFIX):
        text = _zenodo_doi_id(text, value)
    elif "://" in text:
        parts = urlsplit(text)
        if parts.hostname in _DOI_HOSTS:
            path = parts.path.strip("/")
            if not path.lower().startswith(_DOI_PREFIX):
                raise ConfigurationError(
                    f"Cannot read a Zenodo record id from the path "
                    f"{parts.path!r}; expected {_DOI_PREFIX}<digits>."
                )
            text = _zenodo_doi_id(path, value)
        elif parts.hostname in _ZENODO_HOSTS:
            segments = [segment for segment in parts.path.split("/") if segment]
            if "doi" in segments:
                joined = "/".join(segments[segments.index("doi") + 1 :])
                if not joined.lower().startswith(_DOI_PREFIX):
                    raise ConfigurationError(
                        f"Cannot read a Zenodo record id from the path "
                        f"{parts.path!r}; expected {_DOI_PREFIX}<digits>."
                    )
                text = _zenodo_doi_id(joined, value)
            else:
                if "records" not in segments and "record" not in segments:
                    raise ConfigurationError(
                        f"Cannot read a Zenodo record id from the path {parts.path!r}."
                    )
                marker = "records" if "records" in segments else "record"
                after = segments[segments.index(marker) + 1 :]
                if not after:
                    raise ConfigurationError(
                        f"Cannot read a Zenodo record id from the path "
                        f"{parts.path!r}; no id follows {marker!r}."
                    )
                text = after[0]
        else:
            raise ConfigurationError(
                f"Cannot read a Zenodo record id from {value!r}; pass the "
                "numeric id, a 10.5281/zenodo DOI, a doi.org URL of one, or "
                "a zenodo.org URL."
            )
    if not text.isdigit():
        raise ConfigurationError(
            f"{value!r} is not a Zenodo record or concept id (expected digits)."
        )
    return text


def normalize_community_slug(value: str) -> str:
    """Return the bare community slug behind ``value``.

    Accepts the bare slug (``ror-data``) and the community URL
    (``https://zenodo.org/communities/ror-data``).
    """
    text = value.strip()
    if "://" in text:
        parts = urlsplit(text)
        if parts.hostname not in _ZENODO_HOSTS:
            raise ConfigurationError(
                f"Cannot read a Zenodo community slug from {value!r}."
            )
        segments = [segment for segment in parts.path.split("/") if segment]
        if "communities" not in segments:
            raise ConfigurationError(
                f"Cannot read a Zenodo community slug from the path {parts.path!r}."
            )
        after = segments[segments.index("communities") + 1 :]
        if not after:
            raise ConfigurationError(
                f"Cannot read a Zenodo community slug from the path "
                f"{parts.path!r}; no slug follows 'communities'."
            )
        text = after[0]
    if not text or "/" in text:
        raise ConfigurationError(f"{value!r} is not a Zenodo community slug.")
    return text


__all__ = ["normalize_community_slug", "normalize_record_id"]

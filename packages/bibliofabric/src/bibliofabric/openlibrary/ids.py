"""Identifier helpers for Open Library keys and ids.

Open Library ids (OLDIDs) are of the form ``OL45804W`` (works),
``OL37509862M`` (editions), and ``OL31353A`` (authors). The API also
accepts the record path (``/works/OL45804W``) and the full URL
(``https://openlibrary.org/works/OL45804W``).
"""

import re

from bibliofabric.exceptions import ConfigurationError

#: A trailing Open Library id: the ``OL`` prefix, digits, and a type letter.
_OLID_RE = re.compile(r"OL\d+[A-Z]")


def normalize_olid(value: str) -> str:
    """Return the bare Open Library id of ``value``.

    ``OL45804W``, ``/works/OL45804W``, and
    ``https://openlibrary.org/works/OL45804W`` all return ``OL45804W``. The
    type letter stays as it is; the API answers the upper-case spelling and
    redirects lower-case input.

    Raises:
        ConfigurationError: ``value`` carries no Open Library id.
    """
    match = _OLID_RE.search(value)
    if match is None:
        raise ConfigurationError(
            f"{value!r} carries no Open Library id (expected OL…W, OL…M, or OL…A)."
        )
    return match.group(0)


def normalize_subject_slug(value: str) -> str:
    """Return the subject slug of ``value``.

    ``Love``, `` love ``, and ``/subjects/love`` all return ``love``:
    lower case, spaces replaced with underscores, and any ``/subjects/``
    prefix removed. This is the spelling the subject routes use in their
    paths.
    """
    slug = value.strip().lower()
    slug = re.sub(r"^(?:https?://[^/]+)?/subjects/", "", slug)
    slug = slug.removesuffix(".json")
    return slug.strip("_").replace(" ", "_")


__all__ = ["normalize_olid", "normalize_subject_slug"]

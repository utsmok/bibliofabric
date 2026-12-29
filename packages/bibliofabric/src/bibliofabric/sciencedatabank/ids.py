"""Identifier helpers of Science Data Bank.

The file tree listing wants a ``dataSetId`` and a ``V<n>`` version; the DOI
of a dataset carries neither. The id is in the landing URL of the DataCite
record (``https://www.scidb.cn/detail?dataSetId=<id>``). These functions read
the id and the version out of such a URL or out of a bare id, and turn the
version text DataCite writes into the spelling the listing wants.
"""

import re
from urllib.parse import parse_qs, urlsplit

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.ids import is_doi, normalize_doi

from .dialect import DOI_PREFIXES

_DATASET_ID = re.compile(r"^[A-Za-z0-9_]+$")
"""Letters, digits, and an underscore: ``eb551586f6154b4f9968eb4a6ad97dac``,
``OA_6d0019d3aaeb422ea89c9ed28361e628``, or ``590917046896689152``."""

_VERSION = re.compile(r"^[vV](\d+)$")

_MAJOR = re.compile(r"^[vV]?(\d+)")


def is_sciencedatabank_doi(value: str) -> bool:
    """Return whether ``value`` is a Science Data Bank DOI.

    A bare DOI or its ``doi.org`` URL reads the same; the case does not
    matter. ``10.57760/sciencedb.018bv`` is one, ``10.5281/zenodo.1`` is not.
    """
    text = value.strip()
    if not is_doi(text):
        return False
    return normalize_doi(text).startswith(DOI_PREFIXES)


def parse_dataset_reference(value: str) -> tuple[str, str | None]:
    """Return the dataSetId and the version that ``value`` names.

    ``value`` is a landing URL such as
    ``https://www.scidb.cn/detail?dataSetId=<id>&version=V2`` or a bare
    dataSetId. The version is ``None`` when the URL names none.

    Raises:
        ConfigurationError: ``value`` is a DOI (it carries no dataSetId;
            read one with ``client.datasets.resolve``) or names no id.
    """
    text = value.strip()
    if is_sciencedatabank_doi(text):
        raise ConfigurationError(
            f"{value!r} is a Science Data Bank DOI, which carries no dataSetId; "
            "read the id and the version behind it with client.datasets.resolve()."
        )
    if "://" in text:
        query = parse_qs(urlsplit(text).query)
        ids = query.get("dataSetId") or []
        dataset_id = ids[0] if ids else ""
        versions = query.get("version") or []
        version = versions[0] if versions else None
    else:
        dataset_id, version = text, None
    if not _DATASET_ID.fullmatch(dataset_id):
        raise ConfigurationError(
            f"{value!r} names no dataSetId; pass a Science Data Bank landing URL "
            "(https://www.scidb.cn/detail?dataSetId=...) or a dataSetId."
        )
    if version is not None:
        version = listing_version(version)
    return dataset_id, version


def listing_version(text: str | None) -> str | None:
    """Return ``text`` in the spelling the listing wants (``V1``, ``V2``).

    DataCite writes ``V3`` on some records and ``1.0.0`` or ``2`` on others;
    the listing names its folders by the major version only. ``None`` comes
    back for an empty text.
    """
    if text is None:
        return None
    match = _MAJOR.match(text.strip())
    return f"V{match.group(1)}" if match else None


def next_version(version: str) -> str | None:
    """Return the version after ``version`` (``V2`` after ``V1``), or ``None``.

    ``None`` means ``version`` is not in the listing's ``V<n>`` spelling.
    """
    match = _VERSION.fullmatch(version)
    return f"V{int(match.group(1)) + 1}" if match else None


__all__ = [
    "is_sciencedatabank_doi",
    "listing_version",
    "next_version",
    "parse_dataset_reference",
]

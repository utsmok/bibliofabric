"""Reads the hits of the PANGAEA search index.

A hit is an Elasticsearch document: ``_id`` is the PANGAEA number,
``_score`` the relevance, and ``_source`` holds denormalized fields plus
``xml-thumb``, a small ``md:SearchResult`` document with the citation, the
extent, and technical entries such as the editorial status, the access
option, and the moratorium end date. :func:`flatten_hit` merges the three
into one record for :class:`~bibliofabric.pangaea.models.PangaeaSearchHit`.
"""

import xml.etree.ElementTree as ET
from typing import Any

from bibliofabric.exceptions import APIError

_MD = "{http://www.pangaea.de/MetaData}"
"""Namespace of the PANGAEA metadata scheme."""

_ENTRIES = {
    "status": ("status", None),
    "status_num": ("status_num", int),
    "DOIRegistryStatus": ("doi_registry_status", None),
    "DOIRegistryStatus_num": ("doi_registry_status_num", int),
    "DOIRegistrationDate": ("doi_registration_date", None),
    "loginOption": ("login_option", None),
    "loginOption_num": ("login_option_num", int),
    "moratoriumUntil": ("moratorium_until", None),
    "hierarchyLevel": ("hierarchy_level", None),
    "collectionType": ("collection_type", None),
    "mimeType": ("mime_type", None),
    "filename": ("file_stem", None),
    "lastModified": ("last_modified", None),
}
"""Technical entries of the thumbnail that become typed fields, with the
type their value takes (``int`` or text)."""

_GEOMETRY = (
    ("west", "westBoundLongitude"),
    ("east", "eastBoundLongitude"),
    ("south", "southBoundLatitude"),
    ("north", "northBoundLatitude"),
)


def flatten_hit(hit: dict[str, Any]) -> dict[str, Any]:
    """Return the search record of one Elasticsearch hit.

    Raises:
        APIError: ``xml-thumb`` is not well-formed XML.
    """
    source = dict(hit.get("_source") or {})
    record: dict[str, Any] = {
        **source,
        "id": hit.get("_id"),
        "score": hit.get("_score"),
    }
    record.update(_thumb(source.get("xml-thumb")))
    return record


def _thumb(xml: str | None) -> dict[str, Any]:
    """Return the fields of a ``md:SearchResult`` thumbnail; no thumbnail is empty."""
    if not xml:
        return {}
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as error:
        raise APIError(
            f"PANGAEA search hit carries an unreadable xml-thumb: {error}",
            body=xml,
        ) from error
    fields: dict[str, Any] = {
        "landing_page": root.get("landingPage"),
        "abstract": _text(root, "abstract"),
    }
    citation = root.find(f"{_MD}citation")
    if citation is not None:
        fields["author_line"] = _text(citation, "author")
        year = _text(citation, "year")
        fields["year"] = int(year) if year and year.isdigit() else None
        fields["title"] = _text(citation, "title")
        fields["dataset_type"] = (citation.findtext(f"{_MD}type") or "").strip() or None
        fields["published"] = _text(citation, "dateTime")
    for field, tag in _GEOMETRY:
        value = _text(root, tag)
        fields[field] = float(value) if value else None
    size = root.find(f"{_MD}size")
    if size is not None:
        value = (size.text or "").strip()
        fields["size_value"] = float(value) if value else None
        fields["size_unit"] = size.get("unit")
    entries = {
        entry.get("key"): entry.get("value")
        for entry in root.iter(f"{_MD}entry")
        if entry.get("key") is not None
    }
    fields["technical_info"] = entries
    for key, value in entries.items():
        mapped = _ENTRIES.get(key)
        if mapped is None:
            continue
        name, cast = mapped
        try:
            fields[name] = cast(value) if cast and value is not None else value
        except ValueError:
            fields[name] = value
    childs = entries.get("collectionChilds") or ""
    fields["children"] = [
        int(number.strip().removeprefix("D"))
        for number in childs.split(",")
        if number.strip().removeprefix("D").isdigit()
    ]
    return {key: value for key, value in fields.items() if value is not None}


def _text(element: ET.Element, tag: str) -> str | None:
    """Return the stripped text of the first descendant ``tag``, or ``None``."""
    value = element.findtext(f".//{_MD}{tag}")
    return value.strip() if value and value.strip() else None


__all__ = ["flatten_hit"]

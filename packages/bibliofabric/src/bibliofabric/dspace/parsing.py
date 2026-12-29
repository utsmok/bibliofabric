"""Shared DSpace parsing for the DOAB and OAPEN clients.

Both sources run DSpace with the same REST search (``/rest/search``) and the
same ``xoai`` OAI-PMH metadata format. This module holds the parsing both
clients share: ``xoai`` metadata trees and REST metadata arrays collapse to
one key-to-values shape, one shared work model covers both clients, and one
mapping turns that work model into an :class:`~bibliofabric.export.ExportRecord`.

REST search responses could not be checked live from the network this code
was written on (both hosts gate datacenter addresses), so the REST envelope
follows the published API guides and third-party clients: a JSON array of
DSpace item objects.
"""

import re
from collections.abc import Mapping, Sequence
from typing import Any
from xml.etree import ElementTree

from pydantic import BaseModel, ConfigDict, model_validator

from bibliofabric import SafeList, SafeStr
from bibliofabric.exceptions import APIError
from bibliofabric.export import ExportAuthor, ExportRecord

#: ElementTree namespace of DSpace's ``xoai`` metadata format.
XOAI_NAMESPACE = "{http://www.lyncode.com/xoai}"

#: Metadata keys whose values the clients map into the shared work model.
#: Locale variants (``dc.title.en_US`` and friends) fold into their base key.
_LOCALE_VARIANTS = ("en_US", "en", "de")


class DspaceBitstream(BaseModel):
    """One attached file of a DSpace item, from ``xoai`` or the REST search.

    ``format`` is the MIME type (``application/pdf``), ``size_bytes`` the
    file size, ``url`` the download or retrieve link, and ``rights`` with
    ``rights_uri`` the license the repository attaches to the file.
    """

    name: SafeStr | None = None
    format: SafeStr | None = None
    size_bytes: int | None = None
    url: SafeStr | None = None
    rights: SafeStr | None = None
    rights_uri: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


def _norm_key(key: str) -> str:
    """Fold a metadata key and its locale variants onto one name."""
    parts = key.split(".")
    if len(parts) > 1 and parts[-1] in _LOCALE_VARIANTS:
        parts.pop()
    return ".".join(parts)


def _merge_fields(pairs: Mapping[str, Sequence[str]]) -> dict[str, list[str]]:
    """Merge locale variants of every key into the base key, in order."""
    merged: dict[str, list[str]] = {}
    for key in pairs:
        base = _norm_key(key)
        target = merged.setdefault(base, [])
        target.extend(pairs[key])
    return merged


def _dedupe(values: Sequence[str]) -> list[str]:
    """Return the values in order without duplicates."""
    seen: set[str] = set()
    out = []
    for value in values:
        if value not in seen:
            seen.add(value)
            out.append(value)
    return out


class DspaceMetadata(BaseModel):
    """The metadata of one DSpace item as qualified-key to values.

    ``fields`` keys are qualified metadata names such as ``dc.title`` and
    ``oapen.identifier.doi``; locale variants of a key (``dc.title.en_US``)
    fold into the base key. REST metadata arrays and parsed ``xoai`` trees
    both produce this shape.
    """

    fields: dict[str, list[str]] = {}
    bitstreams: list[DspaceBitstream] = []

    model_config = ConfigDict(extra="allow")

    def values(self, key: str) -> list[str]:
        """Return every value of ``key``, or ``[]`` when the item has none."""
        return self.fields.get(key, [])

    def first(self, key: str) -> str | None:
        """Return the first value of ``key``, or ``None`` when absent."""
        values = self.values(key)
        return values[0] if values else None

    @property
    def handle(self) -> str | None:
        """The item handle (``20.500.12854/62823``) from ``dc.identifier.uri``."""
        for value in self.values("dc.identifier.uri"):
            marker = "/handle/"
            if marker in value:
                return value.split(marker, 1)[1].strip()
        return None

    @property
    def work_type(self) -> str | None:
        """The ``dc.type`` value (``book`` or ``chapter`` on both sources)."""
        return self.first("dc.type")


def parse_xoai_metadata(metadata_xml: str) -> DspaceMetadata:
    """Parse the raw ``xoai`` metadata of one OAI record.

    ``element`` names join into the qualified key; the wildcard and
    ``none`` segments DSpace uses for missing languages drop out. Only
    ``field`` elements named ``value`` become metadata values; bitstreams
    under ``bundles`` become :class:`DspaceBitstream` entries.
    """
    root = ElementTree.fromstring(metadata_xml)
    container = root.find(f".//{XOAI_NAMESPACE}metadata")
    if container is None:
        container = root
    fields: dict[str, list[str]] = {}
    raw_bitstreams: list[tuple[tuple[str, ...], str, str]] = []

    def walk(element: ElementTree.Element, path: tuple[str, ...]) -> None:
        name = element.get("name")
        if name is None:
            return
        path = (*path, name)
        fields_path = tuple(p for p in path if p not in ("*", "none"))
        for field_el in element.findall(XOAI_NAMESPACE + "field"):
            field_name = field_el.get("name") or ""
            text = (field_el.text or "").strip()
            if not text:
                continue
            if field_name == "value":
                key = ".".join(fields_path)
                if key:
                    fields.setdefault(key, []).append(text)
            elif path[-1] == "bitstream":
                raw_bitstreams.append((path, field_name, text))
        for child in element.findall(XOAI_NAMESPACE + "element"):
            walk(child, path)

    for element in container.findall(XOAI_NAMESPACE + "element"):
        walk(element, ())

    return DspaceMetadata(
        fields=_merge_fields(fields),
        bitstreams=_coalesce_bitstreams(raw_bitstreams),
    )


def _coalesce_bitstreams(
    raw: list[tuple[tuple[str, ...], str, str]],
) -> list[DspaceBitstream]:
    """Group consecutive bitstream field triples into models."""
    groups: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    current_path: tuple[str, ...] | None = None
    for path, field_name, text in raw:
        if path[-1] != "bitstream":
            continue
        if current is None or path != current_path:
            current = {}
            current_path = path
            groups.append(current)
        current[field_name] = text
    return [
        DspaceBitstream(
            name=group.get("name"),
            format=group.get("format"),
            size_bytes=int(group["size"]) if group.get("size", "").isdigit() else None,
            url=group.get("url"),
            rights=group.get("rights"),
            rights_uri=group.get("rightsuri"),
        )
        for group in groups
    ]


def rest_metadata(metadata: Sequence[Mapping[str, Any]]) -> DspaceMetadata:
    """Build :class:`DspaceMetadata` from a REST item metadata array.

    DSpace serves ``[{"key": "dc.title", "value": "..."}, ...]``; values
    that are not strings stringify first.
    """
    pairs: dict[str, list[str]] = {}
    for entry in metadata:
        key = entry.get("key")
        value = entry.get("value")
        if not key or value is None:
            continue
        pairs.setdefault(str(key), []).append(str(value))
    return DspaceMetadata(fields=_merge_fields(pairs))


def rest_bitstreams(bitstreams: Sequence[Mapping[str, Any]]) -> list[DspaceBitstream]:
    """Build bitstream models from a REST item bitstream array.

    DSpace names the MIME type ``mimeType`` and the download link
    ``retrieveLink``; the ``xoai`` spelling uses ``format`` and ``url``.
    """
    out = []
    for entry in bitstreams:
        size = entry.get("sizeBytes", entry.get("size"))
        out.append(
            DspaceBitstream(
                name=entry.get("name"),
                format=entry.get("mimeType", entry.get("format")),
                size_bytes=int(size) if isinstance(size, int) else None,
                url=entry.get("retrieveLink", entry.get("url")),
                rights=entry.get("rights"),
                rights_uri=entry.get("rightsuri"),
            )
        )
    return out


def normalize_doi(value: str) -> str:
    """Return the bare lower-case DOI behind ``value``.

    Accepts bare DOIs (``10.36253/978-88-5518-646-9.13``) and
    ``https://doi.org/`` spellings.
    """
    text = value.strip()
    for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
        if text.lower().startswith(prefix):
            text = text[len(prefix) :]
            break
    return text.lower()


class DspaceWork(BaseModel):
    """One book or chapter of a DSpace-based OA book repository.

    The field set is the common subset of DOAB and the OAPEN Library.
    ``doi`` is a bare lower-case DOI, ``handle`` the DSpace handle path,
    and ``work_type`` the raw ``dc.type`` value (``book`` or ``chapter``).
    Fields the record does not carry stay ``None`` or empty.

    A REST search item validates directly: a mapping with a ``metadata``
    array converts through :func:`rest_metadata`. An OAI ``xoai`` record
    converts through :meth:`from_oai`.
    """

    uuid: SafeStr | None = None
    handle: SafeStr | None = None
    title: SafeStr | None = None
    alternative_titles: SafeList[str] = []
    work_type: SafeStr | None = None
    authors: SafeList[str] = []
    editors: SafeList[str] = []
    year: int | None = None
    date_issued: SafeStr | None = None
    doi: str | None = None
    isbns: SafeList[str] = []
    issns: SafeList[str] = []
    url: SafeStr | None = None
    publisher: SafeStr | None = None
    publisher_id: SafeStr | None = None
    imprint: SafeStr | None = None
    place: SafeStr | None = None
    abstract: str | None = None
    subjects: SafeList[str] = []
    classifications: SafeList[str] = []
    collections: SafeList[str] = []
    language: SafeStr | None = None
    license: SafeStr | None = None
    license_uri: SafeStr | None = None
    series: SafeStr | None = None
    series_number: SafeStr | None = None
    part_of_title: SafeStr | None = None
    part_of_id: SafeStr | None = None
    pages: SafeStr | None = None
    funders: SafeList[str] = []
    funder_dois: SafeList[str] = []
    bitstreams: list[DspaceBitstream] = []

    model_config = ConfigDict(extra="allow")

    @model_validator(mode="before")
    @classmethod
    def _from_rest_item(cls, data: Any) -> Any:
        """Convert a REST search item (``metadata`` array) into work fields."""
        if not isinstance(data, Mapping) or not isinstance(
            data.get("metadata"), (list, tuple)
        ):
            return data
        meta = rest_metadata(data["metadata"])
        fields = work_fields(meta)
        fields["uuid"] = data.get("uuid")
        fields["handle"] = data.get("handle") or meta.handle
        if not fields.get("title") and data.get("name"):
            fields["title"] = data["name"]
        if data.get("bitstreams"):
            fields["bitstreams"] = rest_bitstreams(data["bitstreams"])
        return fields

    @classmethod
    def from_oai(cls, record: Any) -> "DspaceWork":
        """Build a work from one ``xoai`` :class:`~bibliofabric.oai.OaiRecord`.

        Pass records harvested with ``metadata_prefix="xoai"``; the raw
        metadata XML carries the qualified metadata keys the shared mapping
        reads. Records flagged deleted in the header raise ``ValueError``.
        """
        header = getattr(record, "header", None)
        if header is not None and header.deleted:
            raise ValueError(f"OAI record {header.identifier!r} is flagged deleted.")
        metadata_xml = record.metadata
        if not metadata_xml:
            raise ValueError(
                f"OAI record {getattr(header, 'identifier', None)!r} carries no "
                "metadata; harvest it with metadata_prefix='xoai'."
            )
        meta = parse_xoai_metadata(metadata_xml)
        fields = work_fields(meta)
        fields["handle"] = fields.get("handle") or meta.handle
        if header is not None and header.identifier:
            identifier = header.identifier
            if (
                not fields.get("handle")
                and identifier.startswith("oai:")
                and ":" in identifier[4:]
            ):
                fields["handle"] = identifier.split(":", 2)[2]
        return cls(**fields)


def work_fields(meta: DspaceMetadata) -> dict[str, Any]:
    """Map :class:`DspaceMetadata` onto :class:`DspaceWork` constructor fields.

    Every field maps from what the record carries; nothing raises when a
    key is missing. Publisher and funder names come from the
    ``linkedItemsMetadata`` blocks the repositories add for their
    relationship fields.
    """
    year: int | None = None
    doi: str | None = None
    doi_value = meta.first("oapen.identifier.doi")
    if doi_value:
        doi = normalize_doi(doi_value)
    issued = meta.first("dc.date.issued")
    if issued and issued[:4].isdigit():
        year = int(issued[:4])
    return {
        "title": meta.first("dc.title"),
        "alternative_titles": meta.values("dc.title.alternative"),
        "work_type": meta.work_type,
        "authors": meta.values("dc.contributor.author"),
        "editors": meta.values("dc.contributor.editor"),
        "year": year,
        "date_issued": issued,
        "doi": doi,
        "isbns": _dedupe(
            meta.values("oapen.relation.isbn")
            + meta.values("oapen.identifier.isbn")
            + meta.values("dc.identifier.isbn")
        ),
        "issns": meta.values("dc.identifier.issn"),
        "url": meta.first("dc.identifier.uri"),
        "publisher": meta.first(
            "linkedItemsMetadata.oapen.relation.isPublishedBy.publisher.name"
        ),
        "publisher_id": meta.first("oapen.relation.isPublishedBy"),
        "imprint": meta.first("oapen.imprint"),
        "place": meta.first("oapen.place.publication"),
        "abstract": meta.first("dc.description.abstract"),
        "subjects": _dedupe(
            meta.values("dc.subject.other") + meta.values("dc.subject")
        ),
        "classifications": meta.values("dc.subject.classification"),
        "collections": meta.values("oapen.collection"),
        "language": meta.first("dc.language"),
        "license": _license_label(meta),
        "license_uri": meta.first("dc.rights.uri") or _bitstream_rights_uri(meta),
        "series": meta.first("dc.relation.ispartofseries"),
        "series_number": meta.first("oapen.series.number")
        or meta.first("dc.seriesnumber"),
        "part_of_title": meta.first(
            "linkedItemsMetadata.oapen.relation.isPartOfBook.dc.title"
        ),
        "part_of_id": meta.first("oapen.relation.isPartOfBook"),
        "pages": meta.first("oapen.pages"),
        "funders": meta.values(
            "linkedItemsMetadata.oapen.relation.isFundedBy.grantor.name"
        ),
        "funder_dois": [
            normalize_doi(value)
            for value in meta.values(
                "linkedItemsMetadata.oapen.relation.isFundedBy.grantor.doi"
            )
        ],
    }


def _license_label(meta: DspaceMetadata) -> str | None:
    """Return the most specific license label the record carries."""
    for bitstream in meta.bitstreams:
        if bitstream.rights:
            return bitstream.rights
    rights = meta.first("dc.rights")
    if rights and not rights.lower().startswith("info:eu-repo"):
        return rights
    return None


def _bitstream_rights_uri(meta: DspaceMetadata) -> str | None:
    for bitstream in meta.bitstreams:
        if bitstream.rights_uri:
            return bitstream.rights_uri
    return None


def work_to_record(work: "DspaceWork", *, source: str) -> ExportRecord:
    """Reduce a shared work model to an :class:`~bibliofabric.export.ExportRecord`.

    ``source`` is the client module name (``doab`` or ``oapen``) and the
    handle is the ``source_id``. Chapters map to type ``chapter`` with the
    parent book as venue; a ``pages`` value of ``97-150`` fills the page
    range. Books map to type ``book``.
    """
    work_type = (work.work_type or "").lower()
    export_type = (
        "chapter"
        if work_type == "chapter"
        else "book"
        if work_type == "book"
        else "other"
    )
    first_page = last_page = None
    if work.pages:
        match = re.fullmatch(r"(\d+)\s*-\s*(\d+)", work.pages.strip())
        if match:
            first_page, last_page = match.group(1), match.group(2)
    authors = tuple(ExportAuthor(name=name) for name in work.authors)
    authors += tuple(ExportAuthor(name=name) for name in work.editors)
    return ExportRecord(
        title=work.title,
        type=export_type,
        authors=authors,
        year=work.year,
        date=work.date_issued,
        venue=work.part_of_title,
        publisher=work.publisher,
        first_page=first_page,
        last_page=last_page,
        doi=work.doi,
        url=work.url,
        isbns=tuple(work.isbns),
        issns=tuple(work.issns),
        abstract=work.abstract,
        keywords=tuple(work.subjects + work.classifications),
        language=work.language,
        license=work.license_uri or work.license,
        funders=tuple(work.funders),
        source=source,
        source_id=work.handle,
        extra={
            "handle": work.handle,
            "uuid": work.uuid,
            "series": work.series,
            "series_number": work.series_number,
            "collections": list(work.collections),
            "imprint": work.imprint,
            "place": work.place,
            "pages": work.pages,
            "work_type": work.work_type,
        },
    )


class DspaceUnwrapper:
    """Unwrapper for the DSpace REST search: the body is an array of items.

    The search routes answer a JSON array of item objects and report no
    total, so ``count()`` stays unsupported on the resources. A body that
    is not a JSON array raises :class:`~bibliofabric.exceptions.APIError`
    instead of reading as an empty result.
    """

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the item objects of the answer array, in order."""
        if not isinstance(body, list):
            raise APIError(
                f"The route answered {type(body).__name__} instead of a JSON array "
                "of items."
            )
        return [item for item in body if isinstance(item, dict)]

    def item(self, body: Any) -> dict[str, Any]:
        """Return the item itself; the single-item routes are unwrapped."""
        if not isinstance(body, dict):
            raise APIError(
                f"The route answered {type(body).__name__} instead of a JSON object."
            )
        return body

    def total(self, body: Any) -> int | None:
        """Return ``None``; DSpace search reports no total."""
        del body
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; DSpace pages by ``offset`` only."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return ``{}``; the search array carries no envelope metadata."""
        del body
        return {}


__all__ = [
    "DspaceBitstream",
    "DspaceMetadata",
    "DspaceUnwrapper",
    "DspaceWork",
    "XOAI_NAMESPACE",
    "normalize_doi",
    "parse_xoai_metadata",
    "rest_bitstreams",
    "rest_metadata",
    "work_fields",
    "work_to_record",
]

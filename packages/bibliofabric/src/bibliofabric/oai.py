"""Typed models and XML helpers for OAI-PMH 2.0 repositories.

The metadata payload of an OAI record depends on the metadata prefix, so
:attr:`OaiRecord.metadata` keeps the raw XML string of the metadata element
plus the prefix and its namespace. :attr:`OaiRecord.dublin_core` carries
the typed parse when the prefix is ``oai_dc``, the one prefix every OAI-PMH
repository must serve, and :attr:`OaiRecord.cerif` carries the typed parse
when the prefix is ``oai_cerif_openaire``, the OpenAIRE CERIF-XML profile
of the CRIS repositories. The typed CERIF models live in
:mod:`bibliofabric.oai_cerif`; modeling every other metadata schema is out
of scope. The harvester client lives
in :mod:`bibliofabric._async.oai` (with a generated sync twin).
"""

from xml.etree import ElementTree

import httpx
from pydantic import BaseModel

from bibliofabric.exceptions import APIError, attached_request
from bibliofabric.oai_cerif import CerifEntity, from_element
from bibliofabric.types import SafeList, SafeStr

#: ElementTree namespace prefix of the OAI-PMH 2.0 schema.
OAI_NAMESPACE = "{http://www.openarchives.org/OAI/2.0/}"

#: Error codes that mean "no results"; the list methods answer empty pages.
EMPTY_ERROR_CODES = frozenset({"noRecordsMatch", "noSetHierarchy"})

#: Error codes that mean "this identifier does not exist".
NOT_FOUND_ERROR_CODES = frozenset({"idDoesNotExist"})

#: Error codes that mean "the request itself is wrong" (caller's mistake).
CONFIGURATION_ERROR_CODES = frozenset(
    {"badArgument", "badVerb", "cannotDisseminateFormat"}
)

#: Error code that means the token expired; the harvest is restartable from
#: the first page, per OAI-PMH 2.0 section 3.5.
RESTARTABLE_ERROR_CODES = frozenset({"badResumptionToken"})

#: The verbs whose answers one :class:`OaiPage` of a resumption chain carries.
OAI_LIST_VERBS = frozenset({"ListRecords", "ListIdentifiers", "ListSets"})

#: The 15 Dublin Core elements of an ``oai_dc`` payload, in schema order.
#: Each element is optional and repeatable.
DC_ELEMENTS: tuple[str, ...] = (
    "title",
    "creator",
    "subject",
    "description",
    "publisher",
    "contributor",
    "date",
    "type",
    "format",
    "identifier",
    "source",
    "language",
    "relation",
    "coverage",
    "rights",
)


class OaiResumptionToken(BaseModel):
    """An OAI-PMH resumption token with its attributes."""

    token: str = ""
    expiration_date: str | None = None
    complete_list_size: int | None = None
    cursor: int | None = None

    model_config = {"extra": "allow"}


class OaiHeader(BaseModel):
    """The header of an OAI record (identifier, datestamp, sets)."""

    identifier: SafeStr | None = None
    datestamp: SafeStr | None = None
    set_spec: SafeList[str] = []
    status: str | None = None

    model_config = {"extra": "allow"}

    @property
    def deleted(self) -> bool:
        """Whether the record carries ``status="deleted"``."""
        return self.status == "deleted"


class OaiDublinCore(BaseModel):
    """The typed ``oai_dc`` payload of one OAI record.

    Every one of the 15 Dublin Core elements is optional and repeatable, so
    each field is a list of strings in document order; an element the
    payload omits answers an empty list. The parser matches the Dublin Core
    element names and ignores attributes such as ``xml:lang`` and elements
    outside the 15 names.
    """

    title: SafeList[str] = []
    creator: SafeList[str] = []
    subject: SafeList[str] = []
    description: SafeList[str] = []
    publisher: SafeList[str] = []
    contributor: SafeList[str] = []
    date: SafeList[str] = []
    type: SafeList[str] = []
    format: SafeList[str] = []
    identifier: SafeList[str] = []
    source: SafeList[str] = []
    language: SafeList[str] = []
    relation: SafeList[str] = []
    coverage: SafeList[str] = []
    rights: SafeList[str] = []


class OaiRecord(BaseModel):
    """One OAI-PMH record.

    ``metadata`` is the raw XML string of the metadata element, tagged with
    the ``metadata_prefix`` that produced it and the namespace URI of that
    prefix. ``about`` holds the raw XML strings of the ``about`` elements.
    ``dublin_core`` is the typed parse of that metadata when the prefix is
    ``oai_dc``, and ``cerif`` the typed parse when the prefix is
    ``oai_cerif_openaire``; for every other prefix both stay ``None`` and
    ``metadata`` carries the raw XML.
    """

    header: OaiHeader | None = None
    metadata: str | None = None
    about: SafeList[str] = []
    metadata_prefix: str | None = None
    metadata_namespace: str | None = None
    dublin_core: OaiDublinCore | None = None
    cerif: CerifEntity | None = None

    model_config = {"extra": "allow"}


class OaiMetadataFormat(BaseModel):
    """One metadata prefix offered by the repository."""

    metadata_prefix: SafeStr | None = None
    schema_url: SafeStr | None = None
    metadata_namespace: SafeStr | None = None

    model_config = {"extra": "allow"}


class OaiSet(BaseModel):
    """One OAI-PMH set (``setSpec``, ``setName``, optional description)."""

    set_spec: SafeStr | None = None
    set_name: SafeStr | None = None
    set_description: str | None = None

    model_config = {"extra": "allow"}


class OaiIdentify(BaseModel):
    """The ``Identify`` answer of the repository."""

    repository_name: SafeStr | None = None
    base_url: SafeStr | None = None
    protocol_version: SafeStr | None = None
    earliest_datestamp: SafeStr | None = None
    deleted_record: SafeStr | None = None
    granularity: SafeStr | None = None
    admin_emails: SafeList[str] = []

    model_config = {"extra": "allow"}


class OaiRequest(BaseModel):
    """The ``request`` element of an answer, with its query attributes."""

    url: SafeStr | None = None
    params: dict[str, str] = {}

    model_config = {"extra": "allow"}


class OaiFormats(BaseModel):
    """The answer of ``ListMetadataFormats``."""

    formats: list[OaiMetadataFormat] = []
    request: OaiRequest | None = None
    response_date: str | None = None

    model_config = {"extra": "allow"}


class OaiIdentifyResponse(BaseModel):
    """The answer of ``Identify``."""

    identify: OaiIdentify | None = None
    request: OaiRequest | None = None
    response_date: str | None = None

    model_config = {"extra": "allow"}


class OaiSets(BaseModel):
    """One page of ``ListSets``."""

    sets: list[OaiSet] = []
    resumption_token: OaiResumptionToken | None = None
    request: OaiRequest | None = None
    response_date: str | None = None

    model_config = {"extra": "allow"}


class OaiIdentifiers(BaseModel):
    """One page of ``ListIdentifiers``."""

    headers: list[OaiHeader] = []
    resumption_token: OaiResumptionToken | None = None
    request: OaiRequest | None = None
    response_date: str | None = None

    model_config = {"extra": "allow"}


class OaiRecords(BaseModel):
    """One page of ``ListRecords``."""

    records: list[OaiRecord] = []
    resumption_token: OaiResumptionToken | None = None
    request: OaiRequest | None = None
    response_date: str | None = None

    model_config = {"extra": "allow"}


class OaiRecordResponse(BaseModel):
    """The answer of ``GetRecord``."""

    record: OaiRecord | None = None
    request: OaiRequest | None = None
    response_date: str | None = None

    model_config = {"extra": "allow"}


class OaiError(BaseModel):
    """The ``error`` element of an OAI-PMH answer.

    A page iterator reports this on :attr:`OaiPage.error` for the codes that
    mean "no results"; every other code raises the mapped exception instead.
    """

    code: str
    message: str = ""


class OaiPage(BaseModel):
    """One page of a ``ListRecords``, ``ListIdentifiers``, or ``ListSets`` chain.

    ``records``, ``headers``, and ``sets`` carry the parsed items of the
    page's verb; the other two item lists stay empty. ``raw_records`` holds
    the serialized ``<record>`` elements of a ``ListRecords`` page when the
    caller asked for them with ``include_raw=True``; a page that answers
    with an ``error`` element has empty item lists and :attr:`error` set.
    """

    records: list[OaiRecord] = []
    raw_records: list[str] = []
    headers: list[OaiHeader] = []
    sets: list[OaiSet] = []
    error: OaiError | None = None
    resumption_token: OaiResumptionToken | None = None
    response_date: str | None = None


def _error(root: ElementTree.Element) -> OaiError | None:
    """Return the ``error`` element of the answer as an :class:`OaiError`."""
    element = root.find(f"{OAI_NAMESPACE}error")
    if element is None:
        return None
    return OaiError(
        code=element.get("code") or "",
        message=(element.text or "").strip(),
    )


def _container(
    root: ElementTree.Element,
    verb: str,
    response: httpx.Response | None = None,
) -> ElementTree.Element:
    """Return the per-verb container element of a successful answer."""
    element = root.find(f"{OAI_NAMESPACE}{verb}")
    if element is None:
        raise APIError(
            f"The OAI-PMH answer carries no {verb} element.",
            request=attached_request(response),
            response=response,
        )
    return element


def _list_page(
    verb: str,
    element: ElementTree.Element,
    metadata_prefix: str,
    *,
    include_raw: bool = False,
) -> OaiPage:
    """Parse the per-verb container element of a ``List*`` answer into a page."""
    if verb == "ListRecords":
        records = [
            _record(item, metadata_prefix)
            for item in element.findall(f"{OAI_NAMESPACE}record")
        ]
        raw_records = (
            [
                ElementTree.tostring(item, encoding="unicode")
                for item in element.findall(f"{OAI_NAMESPACE}record")
            ]
            if include_raw
            else []
        )
        return OaiPage(
            records=records,
            raw_records=raw_records,
            resumption_token=_resumption_token(element),
        )
    if verb == "ListIdentifiers":
        return OaiPage(
            headers=[
                _header(item) for item in element.findall(f"{OAI_NAMESPACE}header")
            ],
            resumption_token=_resumption_token(element),
        )
    return OaiPage(
        sets=[
            OaiSet(
                set_spec=_text(item, "setSpec"),
                set_name=_text(item, "setName"),
                set_description=_raw(item, "setDescription"),
            )
            for item in element.findall(f"{OAI_NAMESPACE}set")
        ],
        resumption_token=_resumption_token(element),
    )


def _wrap(wrapped, root: ElementTree.Element):
    """Fill ``response_date`` and ``request`` on an answer model."""
    wrapped.response_date = root.findtext(f"{OAI_NAMESPACE}responseDate")
    request_el = root.find(f"{OAI_NAMESPACE}request")
    if request_el is not None:
        wrapped.request = OaiRequest(
            url=request_el.text or "",
            params=dict(request_el.attrib),
        )
    return wrapped


def _text(element: ElementTree.Element, path: str) -> str | None:
    found = element.findtext(f"{OAI_NAMESPACE}{path}")
    return found if found is None else found.strip()


def _raw(element: ElementTree.Element, path: str) -> str | None:
    found = element.find(f"{OAI_NAMESPACE}{path}")
    if found is None:
        return None
    return ElementTree.tostring(found, encoding="unicode")


def _header(element: ElementTree.Element) -> OaiHeader:
    return OaiHeader(
        identifier=_text(element, "identifier"),
        datestamp=_text(element, "datestamp"),
        set_spec=[
            (item.text or "") for item in element.findall(f"{OAI_NAMESPACE}setSpec")
        ],
        status=element.get("status"),
    )


def _dublin_core(element: ElementTree.Element) -> OaiDublinCore:
    """Parse an ``oai_dc:dc`` element into an :class:`OaiDublinCore`."""
    values: dict[str, list[str]] = {name: [] for name in DC_ELEMENTS}
    for child in element.iter():
        name = child.tag.rpartition("}")[2]
        if name in values:
            text = (child.text or "").strip()
            if text:
                values[name].append(text)
    return OaiDublinCore(**values)


def _record(element: ElementTree.Element, metadata_prefix: str) -> OaiRecord:
    header_el = element.find(f"{OAI_NAMESPACE}header")
    metadata_el = element.find(f"{OAI_NAMESPACE}metadata")
    namespace = None
    if metadata_el is not None and len(metadata_el):
        tag = metadata_el[0].tag
        if tag.startswith("{"):
            namespace = tag.split("}", 1)[0].lstrip("{") or None
    about = [
        ElementTree.tostring(item, encoding="unicode")
        for item in element.findall(f"{OAI_NAMESPACE}about")
    ]
    dublin_core = None
    cerif = None
    if metadata_prefix == "oai_dc" and metadata_el is not None and len(metadata_el):
        dublin_core = _dublin_core(metadata_el[0])
    if (
        metadata_prefix == "oai_cerif_openaire"
        and metadata_el is not None
        and len(metadata_el)
    ):
        cerif = from_element(metadata_el)
    return OaiRecord(
        header=_header(header_el) if header_el is not None else None,
        metadata=(
            ElementTree.tostring(metadata_el, encoding="unicode")
            if metadata_el is not None
            else None
        ),
        about=about,
        metadata_prefix=metadata_prefix,
        metadata_namespace=namespace,
        dublin_core=dublin_core,
        cerif=cerif,
    )


def _resumption_token(element: ElementTree.Element) -> OaiResumptionToken | None:
    found = element.find(f"{OAI_NAMESPACE}resumptionToken")
    if found is None:
        return None
    return OaiResumptionToken(
        token=(found.text or "").strip(),
        expiration_date=found.get("expirationDate"),
        complete_list_size=_int(found.get("completeListSize")),
        cursor=_int(found.get("cursor")),
    )


def _int(value: str | None) -> int | None:
    if value is None or not value.isdigit():
        return None
    return int(value)


__all__ = [
    "CONFIGURATION_ERROR_CODES",
    "DC_ELEMENTS",
    "EMPTY_ERROR_CODES",
    "NOT_FOUND_ERROR_CODES",
    "OAI_LIST_VERBS",
    "OAI_NAMESPACE",
    "OaiDublinCore",
    "OaiError",
    "OaiFormats",
    "OaiHeader",
    "OaiIdentify",
    "OaiIdentifyResponse",
    "OaiIdentifiers",
    "OaiMetadataFormat",
    "OaiPage",
    "OaiRecord",
    "OaiRecordResponse",
    "OaiRecords",
    "OaiRequest",
    "OaiResumptionToken",
    "OaiSet",
    "OaiSets",
    "RESTARTABLE_ERROR_CODES",
]

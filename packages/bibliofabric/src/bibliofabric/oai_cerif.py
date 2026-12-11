"""Typed models for the OpenAIRE CERIF-XML metadata profile of OAI-PMH.

The OpenAIRE Guidelines for CRIS Managers define the ``oai_cerif_openaire``
metadata format that CRIS systems such as Elsevier Pure expose on their
OAI-PMH endpoints. A record under that prefix carries one payload element
per CRIS entity (``Publication``, ``Person``, ``OrgUnit``, ``Project``,
``Product``, and others). :func:`from_element` parses the payload into the
typed model that fits its element name and answers ``None`` for entity
types that bibliofabric does not model, so unknown or new elements never
fail a harvest; ``record.metadata`` still keeps the raw XML.

The parser matches element local names and ignores namespaces and
attributes, so profile 1.1 and 1.2 answers parse the same way.
"""

from xml.etree import ElementTree

from pydantic import BaseModel

from bibliofabric.types import SafeList, SafeStr

#: Element namespace of the CERIF-XML profile 1.1 that the guidelines define.
#: Repositories may serve 1.2; the parser matches local names, not namespaces.
CERIF_NAMESPACE = "https://www.openaire.eu/cerif-profile/1.1/"

_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


class CerifLocalizedString(BaseModel):
    """One multilingual string: the text and its ``xml:lang`` tag."""

    lang: str | None = None
    value: SafeStr = ""


class CerifIdentifier(BaseModel):
    """One external identifier with its scheme (``type`` attribute)."""

    type: str | None = None
    value: SafeStr = ""


class CerifPersonName(BaseModel):
    """The structured name of a person."""

    family_names: SafeStr = ""
    first_names: SafeStr = ""
    other_names: SafeStr = ""


class CerifPerson(BaseModel):
    """A CRIS person, embedded or as the payload of a persons record.

    ``id`` is the CRIS internal identifier; the affiliation list holds the
    referenced organisation units with their names.
    """

    id: str | None = None
    name: CerifPersonName | None = None
    orcid: str | None = None
    researcher_id: str | None = None
    scopus_author_id: str | None = None
    isni: str | None = None
    dai: str | None = None
    identifiers: list[CerifIdentifier] = []
    electronic_addresses: SafeList[str] = []
    affiliations: list["CerifOrgUnit"] = []


class CerifOrgUnit(BaseModel):
    """A CRIS organisation unit, embedded or as the payload of an orgunits record.

    ``ror_id``, ``grid``, ``isni``, and ``fundref_id`` hold the dedicated
    profile elements; ``identifiers`` holds every ``Identifier`` element
    with its ``type`` attribute (ROR, GRID, Scopus affiliation ID, and so
    on). ``part_of`` is the parent organisation unit when the payload
    embeds one.
    """

    id: str | None = None
    type: str | None = None
    acronym: str | None = None
    names: list[CerifLocalizedString] = []
    ror_id: str | None = None
    grid: str | None = None
    isni: str | None = None
    fundref_id: str | None = None
    identifiers: list[CerifIdentifier] = []
    electronic_addresses: SafeList[str] = []
    part_of: "CerifOrgUnit | None" = None


class CerifContributor(BaseModel):
    """One person or organisation contribution to an output.

    This models the ``Author``, ``Editor``, ``Publisher``, ``Creator``,
    and the project consortium roles; exactly one of ``person`` and
    ``org_unit`` is set when the payload embeds the agent, and
    ``affiliations`` lists the organisation units of a person
    contribution.
    """

    display_name: str | None = None
    person: CerifPerson | None = None
    org_unit: CerifOrgUnit | None = None
    affiliations: list[CerifOrgUnit] = []


class CerifFunding(BaseModel):
    """A funding stream, embedded in ``OriginatesFrom`` or ``Funded``."""

    id: str | None = None
    acronym: str | None = None
    names: list[CerifLocalizedString] = []
    descriptions: list[CerifLocalizedString] = []
    identifiers: list[CerifIdentifier] = []


class CerifProject(BaseModel):
    """A research project, embedded in ``OriginatesFrom`` or as a payload."""

    id: str | None = None
    type: str | None = None
    acronym: str | None = None
    titles: list[CerifLocalizedString] = []
    identifiers: list[CerifIdentifier] = []
    start_date: str | None = None
    end_date: str | None = None
    consortium: list[CerifContributor] = []
    team: list[CerifContributor] = []
    funded_by: list[CerifFunding] = []
    subjects: SafeList[str] = []
    keywords: list[CerifLocalizedString] = []
    abstracts: list[CerifLocalizedString] = []
    status: SafeList[str] = []


class CerifEvent(BaseModel):
    """An event such as a conference, embedded in ``PresentedAt``."""

    id: str | None = None
    names: list[CerifLocalizedString] = []
    acronyms: list[CerifLocalizedString] = []
    places: list[CerifLocalizedString] = []
    start_date: str | None = None
    end_date: str | None = None


class CerifPublication(BaseModel):
    """A publication, as the payload of a publications record or embedded
    as a source, container, or reference.

    ``type`` is the COAR publication type URI, ``access_right`` the COAR
    access right URI. ``published_in`` is the journal or serial the
    publication appeared in, ``part_of`` the containing publication. The
    ``originates_from`` list holds the projects and funding streams that
    produced the publication.
    """

    id: str | None = None
    type: str | None = None
    language: str | None = None
    titles: list[CerifLocalizedString] = []
    subtitles: list[CerifLocalizedString] = []
    name_abbreviations: list[CerifLocalizedString] = []
    published_in: "CerifPublication | None" = None
    part_of: "CerifPublication | None" = None
    publication_date: str | None = None
    number: str | None = None
    volume: str | None = None
    issue: str | None = None
    edition: str | None = None
    start_page: str | None = None
    end_page: str | None = None
    doi: str | None = None
    handle: str | None = None
    pmcid: str | None = None
    isi_number: str | None = None
    scp_number: str | None = None
    urn: str | None = None
    zdb_id: str | None = None
    url: str | None = None
    issns: SafeList[str] = []
    isbns: SafeList[str] = []
    authors: list[CerifContributor] = []
    editors: list[CerifContributor] = []
    publishers: list[CerifContributor] = []
    licenses: SafeList[str] = []
    subjects: SafeList[str] = []
    keywords: list[CerifLocalizedString] = []
    abstracts: list[CerifLocalizedString] = []
    status: SafeList[str] = []
    originates_from: list["CerifProject | CerifFunding"] = []
    presented_at: list[CerifEvent] = []
    references: list["CerifPublication | CerifProduct"] = []
    access_right: str | None = None


class CerifProduct(BaseModel):
    """A research product such as a dataset or software, as a payload or
    embedded as a reference.

    ``type`` is the COAR product type URI.
    """

    id: str | None = None
    type: str | None = None
    languages: SafeList[str] = []
    names: list[CerifLocalizedString] = []
    version_info: str | None = None
    ark: str | None = None
    doi: str | None = None
    handle: str | None = None
    url: str | None = None
    urn: str | None = None
    creators: list[CerifContributor] = []
    publishers: list[CerifContributor] = []
    licenses: SafeList[str] = []
    descriptions: list[CerifLocalizedString] = []
    subjects: SafeList[str] = []
    keywords: list[CerifLocalizedString] = []
    part_of: "CerifProduct | None" = None
    originates_from: list["CerifProject | CerifFunding"] = []
    references: list["CerifPublication | CerifProduct"] = []
    access_right: str | None = None


#: The typed parse of one ``oai_cerif_openaire`` payload.
CerifEntity = (
    CerifPublication | CerifPerson | CerifOrgUnit | CerifProject | CerifProduct
)


def _local(element: ElementTree.Element) -> str:
    """Return the local name of an element, whatever namespace it carries."""
    tag = element.tag
    return tag.rpartition("}")[2] if isinstance(tag, str) else ""


def _children(element: ElementTree.Element, name: str) -> list[ElementTree.Element]:
    """Return the direct children whose local name fits ``name``."""
    return [
        child
        for child in element
        if isinstance(child.tag, str) and _local(child) == name
    ]


def _first(element: ElementTree.Element, name: str) -> ElementTree.Element | None:
    """Return the first direct child whose local name fits ``name``."""
    for child in element:
        if isinstance(child.tag, str) and _local(child) == name:
            return child
    return None


def _text_of(element: ElementTree.Element) -> str:
    """Return the stripped text of an element."""
    return (element.text or "").strip()


def _text_of_first(element: ElementTree.Element, name: str) -> str | None:
    """Return the stripped text of the first child that fits ``name``."""
    found = _first(element, name)
    return None if found is None else _text_of(found)


def _optional_text(element: ElementTree.Element, name: str) -> str | None:
    """Like :func:`_text_of_first`, but an empty text answers ``None``."""
    text = _text_of_first(element, name)
    return text or None


def _localized(element: ElementTree.Element) -> CerifLocalizedString:
    """Read one multilingual string element with its ``xml:lang`` tag."""
    return CerifLocalizedString(
        lang=element.get(_XML_LANG) or element.get("lang"),
        value=_text_of(element),
    )


def _localized_list(
    element: ElementTree.Element, name: str
) -> list[CerifLocalizedString]:
    """Read the repeatable multilingual children, dropping empty ones."""
    return [
        localized
        for localized in (_localized(child) for child in _children(element, name))
        if localized.value
    ]


def _text_list(element: ElementTree.Element, name: str) -> list[str]:
    """Read the repeatable plain-text children, dropping empty ones."""
    return [
        text for text in (_text_of(child) for child in _children(element, name)) if text
    ]


def _identifier(element: ElementTree.Element) -> CerifIdentifier:
    return CerifIdentifier(type=element.get("type"), value=_text_of(element))


def _identifier_list(element: ElementTree.Element) -> list[CerifIdentifier]:
    return [_identifier(child) for child in _children(element, "Identifier")]


def _person_name(element: ElementTree.Element) -> CerifPersonName:
    return CerifPersonName(
        family_names=_text_of_first(element, "FamilyNames") or "",
        first_names=_text_of_first(element, "FirstNames") or "",
        other_names=_text_of_first(element, "OtherNames") or "",
    )


def _parse_person(element: ElementTree.Element) -> CerifPerson:
    name = _first(element, "PersonName")
    return CerifPerson(
        id=element.get("id"),
        name=_person_name(name) if name is not None else None,
        orcid=_optional_text(element, "ORCID"),
        researcher_id=_optional_text(element, "ResearcherID"),
        scopus_author_id=_optional_text(element, "ScopusAuthorID"),
        isni=_optional_text(element, "ISNI"),
        dai=_optional_text(element, "DAI"),
        identifiers=_identifier_list(element),
        electronic_addresses=_text_list(element, "ElectronicAddress"),
        affiliations=_affiliations(element),
    )


def _parse_org_unit(element: ElementTree.Element) -> CerifOrgUnit:
    part_of = _first(element, "PartOf")
    part_of_unit = _first(part_of, "OrgUnit") if part_of is not None else None
    return CerifOrgUnit(
        id=element.get("id"),
        type=_optional_text(element, "Type"),
        acronym=_optional_text(element, "Acronym"),
        names=_localized_list(element, "Name"),
        ror_id=_optional_text(element, "RORID"),
        grid=_optional_text(element, "GRID"),
        isni=_optional_text(element, "ISNI"),
        fundref_id=_optional_text(element, "FundRefID"),
        identifiers=_identifier_list(element),
        electronic_addresses=_text_list(element, "ElectronicAddress"),
        part_of=_parse_org_unit(part_of_unit) if part_of_unit is not None else None,
    )


def _parse_affiliation(
    element: ElementTree.Element,
) -> CerifOrgUnit | None:
    """Parse one ``Affiliation`` element into its embedded organisation unit."""
    unit = _first(element, "OrgUnit")
    return _parse_org_unit(unit) if unit is not None else None


def _affiliations(element: ElementTree.Element) -> list[CerifOrgUnit]:
    parsed = (_parse_affiliation(child) for child in _children(element, "Affiliation"))
    return [unit for unit in parsed if unit is not None]


def _parse_contributor(element: ElementTree.Element) -> CerifContributor:
    person = _first(element, "Person")
    unit = _first(element, "OrgUnit")
    return CerifContributor(
        display_name=_optional_text(element, "DisplayName"),
        person=_parse_person(person) if person is not None else None,
        org_unit=_parse_org_unit(unit) if unit is not None else None,
        affiliations=_affiliations(element),
    )


def _contributors(
    element: ElementTree.Element, container: str, role: str
) -> list[CerifContributor]:
    """Read ``<container><role>...</role></container>`` contributions."""
    wrapper = _first(element, container)
    if wrapper is None:
        return []
    return [_parse_contributor(child) for child in _children(wrapper, role)]


def _parse_funding(element: ElementTree.Element) -> CerifFunding:
    return CerifFunding(
        id=element.get("id"),
        acronym=_optional_text(element, "Acronym"),
        names=_localized_list(element, "Name"),
        descriptions=_localized_list(element, "Description"),
        identifiers=_identifier_list(element),
    )


def _parse_project(element: ElementTree.Element) -> CerifProject:
    consortium: list[CerifContributor] = []
    consortium_el = _first(element, "Consortium")
    if consortium_el is not None:
        for role in (
            "Coordinator",
            "Partner",
            "Contractor",
            "InkindContributor",
            "Member",
        ):
            consortium.extend(
                _parse_contributor(child) for child in _children(consortium_el, role)
            )
    team: list[CerifContributor] = []
    team_el = _first(element, "Team")
    if team_el is not None:
        for role in ("PrincipalInvestigator", "Contact", "Member"):
            team.extend(_parse_contributor(child) for child in _children(team_el, role))
    funded_by: list[CerifFunding] = []
    funded_el = _first(element, "Funded")
    if funded_el is not None:
        for by in _children(funded_el, "By"):
            funded_by.extend(
                _parse_funding(child) for child in _children(by, "Funding")
            )
    return CerifProject(
        id=element.get("id"),
        type=_optional_text(element, "Type"),
        acronym=_optional_text(element, "Acronym"),
        titles=_localized_list(element, "Title"),
        identifiers=_identifier_list(element),
        start_date=_optional_text(element, "StartDate"),
        end_date=_optional_text(element, "EndDate"),
        consortium=consortium,
        team=team,
        funded_by=funded_by,
        subjects=_text_list(element, "Subject"),
        keywords=_localized_list(element, "Keyword"),
        abstracts=_localized_list(element, "Abstract"),
        status=_text_list(element, "Status"),
    )


def _parse_event(element: ElementTree.Element) -> CerifEvent:
    return CerifEvent(
        id=element.get("id"),
        names=_localized_list(element, "Name"),
        acronyms=_localized_list(element, "Acronym"),
        places=_localized_list(element, "Place"),
        start_date=_optional_text(element, "StartDate"),
        end_date=_optional_text(element, "EndDate"),
    )


def _originates_from(element: ElementTree.Element) -> list[CerifProject | CerifFunding]:
    """Parse the ``OriginatesFrom`` links into projects and funding streams."""
    parsed: list[CerifProject | CerifFunding] = []
    for child in _children(element, "OriginatesFrom"):
        project = _first(child, "Project")
        if project is not None:
            parsed.append(_parse_project(project))
            continue
        funding = _first(child, "Funding")
        if funding is not None:
            parsed.append(_parse_funding(funding))
    return parsed


def _references(
    element: ElementTree.Element,
) -> list[CerifPublication | CerifProduct]:
    """Parse the ``References`` links into publications and products."""
    parsed: list[CerifPublication | CerifProduct] = []
    for child in _children(element, "References"):
        publication = _first(child, "Publication")
        if publication is not None:
            parsed.append(_parse_publication(publication))
            continue
        product = _first(child, "Product")
        if product is not None:
            parsed.append(_parse_product(product))
    return parsed


def _parse_publication(element: ElementTree.Element) -> CerifPublication:
    published_in = _first(element, "PublishedIn")
    published_in_el = (
        _first(published_in, "Publication") if published_in is not None else None
    )
    part_of = _first(element, "PartOf")
    part_of_el = _first(part_of, "Publication") if part_of is not None else None
    presented_at: list[CerifEvent] = []
    for child in _children(element, "PresentedAt"):
        event = _first(child, "Event")
        if event is not None:
            presented_at.append(_parse_event(event))
    return CerifPublication(
        id=element.get("id"),
        type=_optional_text(element, "Type"),
        language=_optional_text(element, "Language"),
        titles=_localized_list(element, "Title"),
        subtitles=_localized_list(element, "Subtitle"),
        name_abbreviations=_localized_list(element, "NameAbbreviation"),
        published_in=(
            _parse_publication(published_in_el) if published_in_el is not None else None
        ),
        part_of=_parse_publication(part_of_el) if part_of_el is not None else None,
        publication_date=_optional_text(element, "PublicationDate"),
        number=_optional_text(element, "Number"),
        volume=_optional_text(element, "Volume"),
        issue=_optional_text(element, "Issue"),
        edition=_optional_text(element, "Edition"),
        start_page=_optional_text(element, "StartPage"),
        end_page=_optional_text(element, "EndPage"),
        doi=_optional_text(element, "DOI"),
        handle=_optional_text(element, "Handle"),
        pmcid=_optional_text(element, "PMCID"),
        isi_number=_optional_text(element, "ISI-Number"),
        scp_number=_optional_text(element, "SCP-Number"),
        urn=_optional_text(element, "URN"),
        zdb_id=_optional_text(element, "ZDB-ID"),
        url=_optional_text(element, "URL"),
        issns=_text_list(element, "ISSN"),
        isbns=_text_list(element, "ISBN"),
        authors=_contributors(element, "Authors", "Author"),
        editors=_contributors(element, "Editors", "Editor"),
        publishers=_contributors(element, "Publishers", "Publisher"),
        licenses=_text_list(element, "License"),
        subjects=_text_list(element, "Subject"),
        keywords=_localized_list(element, "Keyword"),
        abstracts=_localized_list(element, "Abstract"),
        status=_text_list(element, "Status"),
        originates_from=_originates_from(element),
        presented_at=presented_at,
        references=_references(element),
        access_right=_optional_text(element, "Access"),
    )


def _parse_product(element: ElementTree.Element) -> CerifProduct:
    part_of = _first(element, "PartOf")
    part_of_el = _first(part_of, "Product") if part_of is not None else None
    return CerifProduct(
        id=element.get("id"),
        type=_optional_text(element, "Type"),
        languages=_text_list(element, "Language"),
        names=_localized_list(element, "Name"),
        version_info=_optional_text(element, "VersionInfo"),
        ark=_optional_text(element, "ARK"),
        doi=_optional_text(element, "DOI"),
        handle=_optional_text(element, "Handle"),
        url=_optional_text(element, "URL"),
        urn=_optional_text(element, "URN"),
        creators=_contributors(element, "Creators", "Creator"),
        publishers=_contributors(element, "Publishers", "Publisher"),
        licenses=_text_list(element, "License"),
        descriptions=_localized_list(element, "Description"),
        subjects=_text_list(element, "Subject"),
        keywords=_localized_list(element, "Keyword"),
        part_of=_parse_product(part_of_el) if part_of_el is not None else None,
        originates_from=_originates_from(element),
        references=_references(element),
        access_right=_optional_text(element, "Access"),
    )


_ENTITY_PARSERS = {
    "Publication": _parse_publication,
    "Person": _parse_person,
    "OrgUnit": _parse_org_unit,
    "Project": _parse_project,
    "Product": _parse_product,
}


def from_element(metadata: ElementTree.Element) -> CerifEntity | None:
    """Parse one CERIF payload element into its typed model.

    ``metadata`` is the ``<metadata>`` element of an OAI record; its first
    child is the payload. The payload element name picks the model. An
    entity type outside the five modelled ones (a patent, a funding
    stream, an equipment item, an event, or a new type a repository
    introduces) answers ``None`` instead of failing.
    """
    if len(metadata) == 0:
        return None
    payload = metadata[0]
    if not isinstance(payload.tag, str):
        return None
    parser = _ENTITY_PARSERS.get(_local(payload))
    return parser(payload) if parser is not None else None


__all__ = [
    "CERIF_NAMESPACE",
    "CerifEntity",
    "CerifEvent",
    "CerifFunding",
    "CerifIdentifier",
    "CerifContributor",
    "CerifLocalizedString",
    "CerifOrgUnit",
    "CerifPerson",
    "CerifPersonName",
    "CerifProduct",
    "CerifProject",
    "CerifPublication",
    "from_element",
]

"""Parser for the ``efetch.fcgi`` PubmedArticleSet XML.

Turns each ``<PubmedArticle>`` element into a dict that validates against
:class:`bibliofabric.pubmed.PubmedArticle`. Uses the stdlib ElementTree over
the root element :func:`bibliofabric.decode.decode_xml` returns; upstream
DTDs are fetched by the receiver, never by this parser.
"""

from xml.etree import ElementTree

import httpx

from bibliofabric.decode import decode_xml
from bibliofabric.exceptions import APIError


def _text(element: ElementTree.Element | None) -> str | None:
    """Return the full text of ``element``, mixed markup flattened.

    Titles and abstracts carry inline markup (``<i>``, ``<sub>``, and the
    like); the concatenated character data is what readers want. Runs of
    whitespace collapse to one space, as upstream line breaks indent titles.
    """
    if element is None:
        return None
    return " ".join("".join(element.itertext()).split()) or None


def _child_text(element: ElementTree.Element, path: str) -> str | None:
    """Return the flattened text of one child at ``path``, when present."""
    return _text(element.find(path))


def _attr(element: ElementTree.Element | None, name: str) -> str | None:
    """Return one attribute of ``element``, or ``None``."""
    if element is None:
        return None
    return element.get(name)


def _parse_pub_date(element: ElementTree.Element | None) -> dict[str, str] | None:
    """Read one component date element into a :class:`PubDate` dict."""
    if element is None:
        return None
    date: dict[str, str] = {}
    for key in ("Year", "Month", "Day"):
        value = _child_text(element, key)
        if value is not None:
            date[key.lower()] = value
    medline_date = _child_text(element, "MedlineDate")
    if medline_date is not None:
        date["medline_date"] = medline_date
    return date or None


def _parse_bool_flag(element: ElementTree.Element | None) -> bool | None:
    """Read an upstream ``Y``/``N`` attribute, ``MajorTopicYN`` and the like."""
    value = _attr(element, "MajorTopicYN")
    if value == "Y":
        return True
    if value == "N":
        return False
    return None


def _parse_journal(article: ElementTree.Element) -> dict[str, object] | None:
    """Read the journal of an article."""
    element = article.find("Journal")
    if element is None:
        return None
    journal: dict[str, object] = {}
    issn = element.find("ISSN")
    if issn is not None:
        journal["issn"] = _text(issn)
        journal["issn_type"] = _attr(issn, "IssnType")
    issue = element.find("JournalIssue")
    if issue is not None:
        journal_issue: dict[str, object] = {}
        journal_issue["cited_medium"] = _attr(issue, "CitedMedium")
        journal_issue["volume"] = _child_text(issue, "Volume")
        journal_issue["issue"] = _child_text(issue, "Issue")
        journal_issue["pub_date"] = _parse_pub_date(issue.find("PubDate"))
        journal["journal_issue"] = journal_issue
    journal["title"] = _child_text(element, "Title")
    journal["iso_abbreviation"] = _child_text(element, "ISOAbbreviation")
    return journal


def _parse_author(author: ElementTree.Element) -> dict[str, object]:
    """Read one author or collective entry."""
    parsed: dict[str, object] = {}
    for wire, key in (
        ("LastName", "last_name"),
        ("ForeName", "fore_name"),
        ("Initials", "initials"),
        ("Suffix", "suffix"),
        ("CollectiveName", "collective_name"),
    ):
        value = _child_text(author, wire)
        if value is not None:
            parsed[key] = value
    affiliations = [
        _text(item)
        for item in author.findall("AffiliationInfo/Affiliation")
        if _text(item) is not None
    ]
    if affiliations:
        parsed["affiliations"] = affiliations
    identifiers = [
        {"source": _attr(identifier, "Source"), "value": _text(identifier)}
        for identifier in author.findall("Identifier")
    ]
    if identifiers:
        parsed["identifiers"] = identifiers
    valid = _attr(author, "ValidYN")
    if valid in ("Y", "N"):
        parsed["valid"] = valid == "Y"
    return parsed


def _parse_article(article: ElementTree.Element) -> dict[str, object]:
    """Read the ``<Article>`` element of a citation."""
    parsed: dict[str, object] = {}
    parsed["pub_model"] = _attr(article, "PubModel")
    parsed["journal"] = _parse_journal(article)
    parsed["title"] = _child_text(article, "ArticleTitle")
    abstract_sections = [
        {
            "label": _attr(section, "Label"),
            "nlm_category": _attr(section, "NlmCategory"),
            "text": _text(section),
        }
        for section in article.findall("Abstract/AbstractText")
    ]
    if abstract_sections:
        parsed["abstract_sections"] = abstract_sections
    authors = [_parse_author(item) for item in article.findall("AuthorList/Author")]
    if authors:
        parsed["authors"] = authors
    languages = [text for item in article.findall("Language") if (text := _text(item))]
    if languages:
        parsed["languages"] = languages
    publication_types = [
        text
        for item in article.findall("PublicationTypeList/PublicationType")
        if (text := _text(item))
    ]
    if publication_types:
        parsed["publication_types"] = publication_types
    article_dates = []
    for date in article.findall("ArticleDate"):
        parsed_date = _parse_pub_date(date)
        if parsed_date is not None:
            article_dates.append(
                {"date_type": _attr(date, "DateType"), "pub_date": parsed_date}
            )
    if article_dates:
        parsed["article_dates"] = article_dates
    elocation = article.find("ELocationID")
    if elocation is not None:
        parsed["elocation_id"] = {
            "eid_type": _attr(elocation, "EIdType"),
            "valid": _attr(elocation, "ValidYN") == "Y",
            "value": _text(elocation),
        }
    pagination = [
        text
        for item in article.findall("Pagination/MedlinePgn")
        if (text := _text(item))
    ]
    if pagination:
        parsed["pagination"] = pagination
    return parsed


def _parse_article_id(element: ElementTree.Element) -> dict[str, str | None]:
    """Read one ``<ArticleId>`` or ``<Identifier>`` element."""
    return {"id_type": _attr(element, "IdType"), "value": _text(element)}


def _parse_citation(citation: ElementTree.Element) -> dict[str, object]:
    """Read the ``<MedlineCitation>`` element."""
    parsed: dict[str, object] = {}
    parsed["status"] = _attr(citation, "Status")
    parsed["owner"] = _attr(citation, "Owner")
    parsed["indexing_method"] = _attr(citation, "IndexingMethod")
    parsed["pmid"] = _child_text(citation, "PMID")
    parsed["date_completed"] = _parse_pub_date(citation.find("DateCompleted"))
    parsed["date_revised"] = _parse_pub_date(citation.find("DateRevised"))
    article = citation.find("Article")
    if article is not None:
        parsed["article"] = _parse_article(article)
    mesh_headings = []
    for heading in citation.findall("MeshHeadingList/MeshHeading"):
        descriptor = heading.find("DescriptorName")
        mesh_headings.append(
            {
                "descriptor": {
                    "name": _text(descriptor),
                    "major_topic": _parse_bool_flag(descriptor),
                },
                "qualifiers": [
                    {
                        "name": _text(qualifier),
                        "major_topic": _parse_bool_flag(qualifier),
                    }
                    for qualifier in heading.findall("QualifierName")
                ],
            }
        )
    if mesh_headings:
        parsed["mesh_headings"] = mesh_headings
    keywords = [
        text
        for item in citation.findall("KeywordList/Keyword")
        if (text := _text(item))
    ]
    if keywords:
        parsed["keywords"] = keywords
    chemicals = [
        {
            "registry_number": _child_text(chemical, "RegistryNumber"),
            "name": _child_text(chemical, "NameOfSubstance"),
        }
        for chemical in citation.findall("ChemicalList/Chemical")
    ]
    if chemicals:
        parsed["chemicals"] = chemicals
    grants = [
        {
            "grant_id": _child_text(grant, "GrantID"),
            "acronym": _child_text(grant, "Acronym"),
            "agency": _child_text(grant, "Agency"),
            "country": _child_text(grant, "Country"),
        }
        for grant in citation.findall("GrantList/Grant")
    ]
    if grants:
        parsed["grants"] = grants
    parsed["vernacular_title"] = (
        _child_text(article, "VernacularTitle") if article is not None else None
    )
    return parsed


def _parse_pubmed_data(record: ElementTree.Element) -> dict[str, object] | None:
    """Read the ``<PubmedData>`` element."""
    element = record.find("PubmedData")
    if element is None:
        return None
    parsed: dict[str, object] = {}
    article_ids = [
        _parse_article_id(item) for item in element.findall("ArticleIdList/ArticleId")
    ]
    if article_ids:
        parsed["article_ids"] = article_ids
    references = [
        {
            "citation": _child_text(reference, "Citation"),
            "article_ids": [
                _parse_article_id(item)
                for item in reference.findall("ArticleIdList/ArticleId")
            ],
        }
        for reference in element.findall("ReferenceList/Reference")
    ]
    if references:
        parsed["references"] = references
    history = []
    for date in element.findall("History/PubMedPubDate"):
        parsed_date = _parse_pub_date(date)
        if parsed_date is not None:
            history.append(
                {"pub_status": _attr(date, "PubStatus"), "pub_date": parsed_date}
            )
    if history:
        parsed["history"] = history
    parsed["publication_status"] = _child_text(element, "PublicationStatus")
    return parsed


def parse_article(element: ElementTree.Element) -> dict[str, object]:
    """Turn one ``<PubmedArticle>`` element into a record dict."""
    record: dict[str, object] = {}
    citation = element.find("MedlineCitation")
    if citation is not None:
        record["medline_citation"] = _parse_citation(citation)
    record["pubmed_data"] = _parse_pubmed_data(element)
    return record


def parse_article_set(response: httpx.Response) -> list[dict[str, object]]:
    """Parse the body of ``response`` into PubMed record dicts.

    Expects a ``PubmedArticleSet`` document. ``<PubmedBookArticle>`` elements
    (book records) are not modeled and are skipped. An ``<eFetchResult>``
    error document raises :class:`bibliofabric.exceptions.APIError` with the
    upstream message.
    """
    root = decode_xml(response)
    if root.tag == "eFetchResult":
        error = _child_text(root, "ERROR")
        raise APIError(
            f"efetch failed: {error or 'unknown upstream error'}", response=response
        )
    if root.tag != "PubmedArticleSet":
        raise APIError(
            f"efetch answered unexpected root element <{root.tag}>", response=response
        )
    return [parse_article(element) for element in root.iter("PubmedArticle")]


__all__ = ["parse_article", "parse_article_set"]

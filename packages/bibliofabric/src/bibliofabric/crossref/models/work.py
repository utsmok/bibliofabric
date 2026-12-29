"""Pydantic models for the Work entity and its nested types.

``Work.tdm_links``, ``Work.elsevier_pii``, and ``Work.preprint_dois`` follow
the link selection and the related-DOI walk of fetchpdf's Crossref
text-and-data-mining source.

Ported from fetchpdf fetchpdf/retrieval/sources/crossref_tdm.py (MIT License, Copyright 2026 Dan Elton).
Ported from fetchpdf fetchpdf/fetchpdf.py (MIT License, Copyright 2026 Dan Elton).
"""

import re
from typing import Any
from urllib.parse import urlsplit

from pydantic import AliasChoices, Field

from bibliofabric.ids import is_doi, normalize_doi

from .base import (
    Assertion,
    ClinicalTrialNumber,
    ContentDomain,
    Contributor,
    CrossrefDate,
    EntityModel,
    Event,
    FunderRef,
    IdSafeStr,
    Institution,
    IssnType,
    JournalIssue,
    LicenseRef,
    Link,
    Reference,
    RelationObject,
    Resource,
    Review,
    SafeInt,
    SafeList,
    SafeStr,
    StandardsBody,
    UpdateTo,
)

#: Host of Elsevier's Article Retrieval API, which an Elsevier link names.
ELSEVIER_HOST = "api.elsevier.com"

#: Elsevier puts the PII inline in its links:
#: ``https://api.elsevier.com/content/article/PII:S0895435621000408?httpAccept=text/xml``.
_PII = re.compile(r"PII:([A-Z0-9]+)", re.IGNORECASE)

#: Relation types that name a preprint: the work has one, or the work is one.
_PREPRINT_RELATIONS = ("has-preprint", "is-preprint-of")


def _update_type(entry: UpdateTo) -> str:
    """Return an entry's lowercased Crossmark update type (``""`` when absent)."""
    return (entry.type or "").lower()


def _update_order(entry: UpdateTo) -> tuple[int, ...]:
    """Return a sortable key for the entry's ``updated`` date.

    Entries carry a millisecond ``timestamp``, ``date-parts``, or neither;
    missing dates sort before dated ones.
    """
    if entry.updated is None:
        return ()
    if entry.updated.timestamp is not None:
        return (entry.updated.timestamp,)
    return tuple(
        part for parts in entry.updated.date_parts for part in parts if part is not None
    )


class Work(EntityModel):
    """A Crossref work record.

    Field names are snake_case with kebab-case aliases matching the live
    API keys (``DOI``, ``container-title``, ``is-referenced-by-count``,
    ...). The Crossref spec is incomplete; ``extra="allow"`` keeps any
    field the API returns but the model does not declare.
    """

    # Identity
    doi: SafeStr | None = Field(None, alias="DOI")
    url: str | None = Field(None, alias="URL")
    title: SafeList[str] = Field(default_factory=list)
    subtitle: SafeList[str] = Field(default_factory=list)
    original_title: SafeList[str] = Field(default_factory=list, alias="original-title")
    short_title: SafeList[str] = Field(default_factory=list, alias="short-title")
    container_title: SafeList[str] = Field(
        default_factory=list, alias="container-title"
    )
    short_container_title: SafeList[str] = Field(
        default_factory=list, alias="short-container-title"
    )
    description: SafeStr | None = None

    # People
    author: SafeList[Contributor] = Field(default_factory=list)
    editor: SafeList[Contributor] = Field(default_factory=list)
    translator: SafeList[Contributor] = Field(default_factory=list)
    chair: SafeList[Contributor] = Field(default_factory=list)

    # Dates
    issued: CrossrefDate | None = None
    published: CrossrefDate | None = None
    published_print: CrossrefDate | None = Field(None, alias="published-print")
    published_online: CrossrefDate | None = Field(None, alias="published-online")
    published_other: CrossrefDate | None = Field(None, alias="published-other")
    created: CrossrefDate | None = None
    deposited: CrossrefDate | None = None
    indexed: CrossrefDate | None = None
    content_created: CrossrefDate | None = Field(None, alias="content-created")
    content_updated: CrossrefDate | None = Field(None, alias="content-updated")
    approved: CrossrefDate | None = None
    posted: CrossrefDate | None = None
    accepted: CrossrefDate | None = None

    # Classification
    type: str | None = None
    subtype: str | None = None
    publisher: SafeStr | None = None
    publisher_location: SafeStr | None = Field(None, alias="publisher-location")
    language: SafeStr | None = None
    subject: SafeList[str] = Field(default_factory=list)

    # Citation metrics
    is_referenced_by_count: SafeInt = Field(0, alias="is-referenced-by-count")
    references_count: SafeInt = Field(
        0, validation_alias=AliasChoices("references-count", "reference-count")
    )
    #: relevance score, present on list items when a query or relevance sort is used
    score: float | None = None
    source: SafeStr | None = None

    # Bibliographic
    issn: SafeList[str] = Field(default_factory=list, alias="ISSN")
    isbn: SafeList[str] = Field(default_factory=list, alias="ISBN")
    issn_type: SafeList[IssnType] = Field(default_factory=list, alias="issn-type")
    isbn_type: SafeList[IssnType] = Field(default_factory=list, alias="isbn-type")
    page: SafeStr | None = None
    volume: SafeStr | None = None
    issue: SafeStr | None = None
    article_number: SafeStr | None = Field(None, alias="article-number")
    edition_number: SafeStr | None = Field(None, alias="edition-number")
    journal_issue: JournalIssue | None = Field(None, alias="journal-issue")

    # Content
    abstract: SafeStr | None = None
    license: SafeList[LicenseRef] = Field(default_factory=list)
    funder: SafeList[FunderRef] = Field(default_factory=list)
    reference: SafeList[Reference] = Field(default_factory=list)
    link: SafeList[Link] = Field(default_factory=list)
    alternative_id: SafeList[str] = Field(default_factory=list, alias="alternative-id")

    # Provenance / relations
    #: bare member id (``"297"``) or ``https://id.crossref.org/member/297`` URI
    member: IdSafeStr | None = None
    #: bare prefix (``"10.1038"``) or ``https://id.crossref.org/prefix/10.1038`` URI
    prefix: IdSafeStr | None = None
    resource: Resource | None = None
    content_domain: ContentDomain | None = Field(None, alias="content-domain")
    #: ``{relation-type: [{id, id-type, asserted-by}]}``; relation types are open-ended
    relation: dict[str, SafeList[RelationObject]] | None = None
    update_policy: SafeStr | None = Field(None, alias="update-policy")
    #: works that updated this one (later versions, corrections, ...);
    #: present on the older records of an update chain
    updated_by: SafeList[UpdateTo] = Field(default_factory=list, alias="updated-by")
    #: works this one updated (earlier versions); present on the newer records
    update_to: SafeList[UpdateTo] = Field(default_factory=list, alias="update-to")
    group_title: SafeStr | None = Field(None, alias="group-title")
    clinical_trial_number: SafeList[ClinicalTrialNumber] = Field(
        default_factory=list, alias="clinical-trial-number"
    )
    #: Live API returns bare archive names (``["CLOCKSS", "LOCKSS", "Portico"]``).
    archive: SafeList[str] = Field(default_factory=list)
    assertion: SafeList[Assertion] = Field(default_factory=list)
    event: Event | None = None
    agent: SafeStr | None = None
    institution: SafeList[Institution] = Field(default_factory=list)
    degree: SafeList[str] = Field(default_factory=list)
    project: SafeList[dict[str, Any]] = Field(default_factory=list)
    """Raw ``project`` dicts: no live record carries the field, and
    ``select=project`` is not a valid select, so the shape is not modeled."""
    standards_body: StandardsBody | None = Field(None, alias="standards-body")
    #: Peer-review metadata on review-type works (``type``, ``stage``, ...).
    review: Review | None = None

    @property
    def primary_title(self) -> str:
        """First title string, or ``""`` when absent (SafeStr-style access)."""
        return self.title[0] if self.title else ""

    @property
    def retractions(self) -> list[UpdateTo]:
        """The ``updated-by`` entries of type ``retraction``.

        Each entry names the DOI of a retraction notice. Crossref lists the
        publisher's notice and the Retraction Watch record separately, so one
        retraction can appear twice with different ``source`` values.
        """
        return [
            entry for entry in self.updated_by if _update_type(entry) == "retraction"
        ]

    @property
    def is_retracted(self) -> bool:
        """Whether a publisher or Retraction Watch reports a retraction.

        A ``reinstatement`` entry dated after the newest retraction cancels
        it, so a work that was retracted and later reinstated is not
        reported as retracted.
        """
        retractions = self.retractions
        if not retractions:
            return False
        reinstatements = [
            _update_order(entry)
            for entry in self.updated_by
            if _update_type(entry) == "reinstatement"
        ]
        if not reinstatements:
            return True
        return max(_update_order(entry) for entry in retractions) > max(reinstatements)

    @property
    def tdm_links(self) -> list[Link]:
        """The ``link`` entries that carry full text, version of record first.

        Only links with ``intended-application="text-mining"`` carry full
        text. Links marked ``similarity-checking`` feed plagiarism checks
        and usually point at a landing page, so they are left out. Links
        with ``content-version="vor"`` come before accepted manuscripts,
        and links that tie keep the order of the record.
        """
        return sorted(
            (
                link
                for link in self.link
                if (link.intended_application or "").lower() == "text-mining"
            ),
            key=lambda link: link.content_version != "vor",
        )

    @property
    def elsevier_pii(self) -> str | None:
        """The PII of an Elsevier article, read from its ``link[].URL``.

        Elsevier names the article inline in its links
        (``.../content/article/PII:S0895435621000408?httpAccept=text/xml``),
        so the PII needs no other lookup. Returns ``None`` when no link
        points at ``api.elsevier.com``.
        """
        for link in self.link:
            url = link.url or ""
            if urlsplit(url).hostname != ELSEVIER_HOST:
                continue
            match = _PII.search(url)
            if match is not None:
                return match.group(1)
        return None

    @property
    def preprint_dois(self) -> list[str]:
        """The DOIs of the preprints related to this work, bare and lowercase.

        Reads the ``has-preprint`` relation (the work has a preprint) and
        ``is-preprint-of`` (the work is a preprint). Ids that are not DOIs
        and the DOI of this work are left out, and a DOI named twice
        appears once.
        """
        own = normalize_doi(self.doi) if self.doi else None
        found: list[str] = []
        for name in _PREPRINT_RELATIONS:
            for related in (self.relation or {}).get(name) or []:
                if related.id is None:
                    continue
                id_type = (related.id_type or "doi").lower()
                doi = normalize_doi(related.id)
                if id_type != "doi" or not is_doi(doi) or doi == own:
                    continue
                if doi not in found:
                    found.append(doi)
        return found

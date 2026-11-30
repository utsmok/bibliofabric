"""Pydantic models for OSF preprint records and their sub-resources.

Field shapes come from live payloads. Attribute names are camelCase on the
wire and snake_case here, mapped with aliases.
"""

from datetime import date, datetime

from pydantic import Field, model_validator

from bibliofabric import SafeList, SafeStr

from .common import OsfModel, OsfResource, relationship_ids


class OsfLicenseRecord(OsfModel):
    """The license block of a preprint (the ``license_record`` attribute)."""

    copyright_holders: SafeList[str] = Field([], alias="copyright_holders")
    year: SafeStr | int | None = None


class OsfSubjectRef(OsfModel):
    """One embedded subject reference (a preprint's ``subjects`` attribute)."""

    id: str | None = None
    text: SafeStr | None = None


class OsfPreprint(OsfResource):
    """One OSF preprint record (one entry of a ``versions`` list too).

    ``has_data_links`` and ``has_prereg_links`` are upstream strings with
    the values ``"yes"``, ``"no"``, ``"available"``, or ``"partially"``,
    not booleans.
    """

    title: SafeStr | None = None
    description: SafeStr | None = None
    doi: SafeStr | None = None
    is_published: bool | None = Field(None, alias="is_published")
    is_latest_version: bool | None = Field(None, alias="is_latest_version")
    is_preprint_orphan: bool | None = Field(None, alias="is_preprint_orphan")
    public: bool | None = None
    has_coi: bool | None = Field(None, alias="has_coi")
    has_data_links: SafeStr | None = Field(None, alias="has_data_links")
    has_prereg_links: SafeStr | None = Field(None, alias="has_prereg_links")
    why_no_data: SafeStr | None = Field(None, alias="why_no_data")
    why_no_prereg: SafeStr | None = Field(None, alias="why_no_prereg")
    date_created: datetime | None = Field(None, alias="date_created")
    date_modified: datetime | None = Field(None, alias="date_modified")
    date_published: datetime | None = Field(None, alias="date_published")
    date_withdrawn: datetime | None = Field(None, alias="date_withdrawn")
    date_last_transitioned: datetime | None = Field(
        None, alias="date_last_transitioned"
    )
    original_publication_date: datetime | date | None = Field(
        None, alias="original_publication_date"
    )
    preprint_doi_created: datetime | None = Field(None, alias="preprint_doi_created")
    default_license_id: SafeStr | None = Field(None, alias="default_license_id")
    license_record: OsfLicenseRecord | None = Field(None, alias="license_record")
    reviews_state: SafeStr | None = Field(None, alias="reviews_state")
    version: int | None = None
    tags: SafeList[str] = []
    data_links: SafeList[str] = Field([], alias="data_links")
    prereg_links: SafeList[str] = Field([], alias="prereg_links")
    prereg_link_info: SafeStr | None = Field(None, alias="prereg_link_info")
    conflict_of_interest_statement: SafeStr | None = Field(
        None, alias="conflict_of_interest_statement"
    )
    custom_publication_citation: SafeStr | None = Field(
        None, alias="custom_publication_citation"
    )
    current_user_permissions: SafeList[str] = Field(
        [], alias="current_user_permissions"
    )
    subjects: SafeList[SafeList[OsfSubjectRef]] = []

    @property
    def provider_id(self) -> str | None:
        """The id of the preprint provider hosting this record."""
        ids = relationship_ids((self.relationships or {}).get("provider"))
        return ids[0] if ids else None

    @property
    def primary_file_id(self) -> str | None:
        """The id of the primary file record."""
        ids = relationship_ids((self.relationships or {}).get("primary_file"))
        return ids[0] if ids else None

    @property
    def node_id(self) -> str | None:
        """The id of the OSF project node backing this preprint, if any."""
        ids = relationship_ids((self.relationships or {}).get("node"))
        return ids[0] if ids else None

    @property
    def html_url(self) -> str | None:
        """The public landing page of the newest version."""
        return (self.links or {}).get("html")


class OsfCitationAuthor(OsfModel):
    """One author entry of a citation (``family`` and ``given`` name)."""

    family: SafeStr | None = None
    given: SafeStr | None = None


class OsfCitation(OsfResource):
    """The citation facts of one preprint (route ``/preprints/{id}/citation/``).

    The attributes carry ``type`` (the citation type, for example
    ``"webpage"``) in the same key the JSON:API envelope uses for its own
    resource type, so the attribute survives as ``citation_type``.
    """

    title: SafeStr | None = None
    author: SafeList[OsfCitationAuthor] = []
    publisher: SafeStr | None = None
    citation_type: SafeStr | None = None

    @model_validator(mode="before")
    @classmethod
    def _keep_citation_type(cls, data: object) -> object:
        """Move the ``type`` attribute aside before the envelope flattening."""
        if (
            isinstance(data, dict)
            and isinstance(data.get("attributes"), dict)
            and "type" in data["attributes"]
        ):
            attributes = dict(data["attributes"])
            data = {**data, "citation_type": attributes.pop("type")}
        return data


class OsfStyledCitation(OsfResource):
    """One rendered citation string (route ``/preprints/{id}/citation/{style}/``)."""

    citation: SafeStr | None = None


class OsfContributor(OsfResource):
    """One contributor entry of a preprint.

    The contributor record carries the position and permission; the person
    record lives behind the ``users`` relationship and is not wrapped here.
    """

    bibliographic: bool | None = None
    index: int | None = None
    permission: SafeStr | None = None
    unregistered_contributor: bool | None = Field(
        None, alias="unregistered_contributor"
    )

    @property
    def user_id(self) -> str | None:
        """The id of the user record behind this contributor."""
        ids = relationship_ids((self.relationships or {}).get("users"))
        return ids[0] if ids else None


class OsfIdentifier(OsfResource):
    """One identifier record of a preprint (usually its registered DOI).

    The collection is empty for most preprints; the ``doi`` attribute of
    the preprint itself carries the DOI whether or not this collection has
    entries. The attribute shape follows the API description and is
    unverified against a populated collection.
    """

    category: SafeStr | None = None
    value: SafeStr | None = None


class OsfInstitution(OsfResource):
    """One institution affiliated with a preprint.

    Every preprint probed answered an empty collection, so only ``name``
    is modeled; the rest stays available as extras.
    """

    name: SafeStr | None = None


class OsfReviewAction(OsfResource):
    """One review action of a preprint (route needs a personal token).

    The route answers 401 without credentials, so no attribute is modeled;
    validated fields stay available as extras. The shape is unverified
    against a live answer.
    """


__all__ = [
    "OsfCitation",
    "OsfCitationAuthor",
    "OsfContributor",
    "OsfIdentifier",
    "OsfInstitution",
    "OsfLicenseRecord",
    "OsfPreprint",
    "OsfReviewAction",
    "OsfStyledCitation",
    "OsfSubjectRef",
]

"""Pydantic models for the GTR-3 API (`https://gtr.ukri.org/api/v3`).

GTR-3 is a separate service from the wrapped GTR-2 API: records carry ISO
dates instead of epoch milliseconds, list envelopes wrap a `paging` object
instead of flat totals, and single-entity routes answer an envelope with the
record under a ``*ListItem`` key. Every field is optional and unknown fields
are kept (``extra="allow"``), because one model covers both the list record
and the merged detail record of its route.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList


class V3PersonName(BaseModel):
    """The name of a person (`personName`). Unknown fields are kept."""

    model_config = ConfigDict(extra="allow")

    first_name: str | None = Field(None, alias="firstName")
    surname: str | None = None
    preferred_name: str | None = Field(None, alias="preferredName")


class V3ExtId(BaseModel):
    """One external identifier of a record (`extId`)."""

    model_config = ConfigDict(extra="allow")

    type: str | None = None
    value: str | None = None


class V3EntityLink(BaseModel):
    """The relationship of a linked entity with the main record."""

    model_config = ConfigDict(extra="allow")

    link_type: str | None = Field(None, alias="linkType")
    rel: str | None = None
    rel_name: str | None = Field(None, alias="relName")
    start_date: datetime | None = Field(None, alias="startDate")
    end_date: datetime | None = Field(None, alias="endDate")


class V3Person(BaseModel):
    """One person of the GTR-3 API.

    List records carry the name fields; `get()` merges the detail envelope,
    so the model also carries the detail-only fields (all optional).
    """

    model_config = ConfigDict(extra="allow")

    id: str | None = None
    href: str | None = None
    ui_path: str | None = Field(None, alias="uiPath")
    person_name: V3PersonName | None = Field(None, alias="personName")
    last_published_update_date: datetime | None = Field(
        None, alias="lastPublishedUpdateDate"
    )

    @property
    def first_name(self) -> str | None:
        """The first name of the person."""
        return self.person_name.first_name if self.person_name else None

    @property
    def surname(self) -> str | None:
        """The surname of the person."""
        return self.person_name.surname if self.person_name else None

    @property
    def preferred_name(self) -> str | None:
        """The preferred name of the person."""
        return self.person_name.preferred_name if self.person_name else None


class V3Organisation(BaseModel):
    """One organisation of the GTR-3 API.

    List records carry the identity fields; `get()` merges the detail
    envelope with its country, postcode, and type fields.
    """

    model_config = ConfigDict(extra="allow")

    id: str | None = None
    href: str | None = None
    ui_path: str | None = Field(None, alias="uiPath")
    name: str | None = None
    region: str | None = None
    ext_id: V3ExtId | None = Field(None, alias="extId")
    country: str | None = None
    postcode: str | None = None
    type: str | None = None
    last_published_update_date: datetime | None = Field(
        None, alias="lastPublishedUpdateDate"
    )


class V3ProjectAdditionalData(BaseModel):
    """Project texts of an award detail record (`projectAdditionalData`)."""

    model_config = ConfigDict(extra="allow")

    abstract_text: str | None = Field(None, alias="abstractText")
    technical_summary: str | None = Field(None, alias="technicalSummary")
    potential_impact: str | None = Field(None, alias="potentialImpact")


class V3AwardAdditionalData(BaseModel):
    """Funding-scheme fields of an award detail record (`awardAdditionalData`)."""

    model_config = ConfigDict(extra="allow")

    scheme: str | None = None
    call: str | None = None
    version_number: int | None = Field(None, alias="versionNumber")
    finance_type: str | None = Field(None, alias="financeType")
    has_publications: bool | None = Field(None, alias="hasPublications")
    has_outcomes: bool | None = Field(None, alias="hasOutcomes")


class V3Classification(BaseModel):
    """One classified concept of an award (`classifications`)."""

    model_config = ConfigDict(extra="allow")

    id: str | None = None
    classification_text: str | None = Field(None, alias="classificationText")
    type: str | None = None
    percentage_funding: float | None = Field(None, alias="percentageFunding")


class V3ParticipantValue(BaseModel):
    """One participating organisation of an award (`participantValues`)."""

    model_config = ConfigDict(extra="allow")

    organisation_id: str | None = Field(None, alias="organisationId")
    ui_path: str | None = Field(None, alias="uiPath")
    organisation_name: str | None = Field(None, alias="organisationName")
    role: str | None = None
    project_cost: float | None = Field(None, alias="projectCost")
    grant_offer: float | None = Field(None, alias="grantOffer")


class V3LinkListItem(BaseModel):
    """One linked entity of an award detail record (`links`)."""

    model_config = ConfigDict(extra="allow")

    entity_link: V3EntityLink | None = Field(None, alias="entityLink")
    person: V3Person | None = Field(None, alias="personListItem")
    organisation: V3Organisation | None = Field(None, alias="organisationListItem")
    award: "V3Award | None" = Field(None, alias="awardListItem")


class V3Award(BaseModel):
    """One award (funded project) of the GTR-3 API.

    List records carry the identity fields; `get()` merges the detail
    envelope, so the model also carries the abstract, scheme, classification,
    participant, and link fields (all optional). Searches that filter by
    person or organisation add `entity_link` to every list record.
    """

    model_config = ConfigDict(extra="allow")

    id: str | None = None
    href: str | None = None
    ui_path: str | None = Field(None, alias="uiPath")
    project_title: str | None = Field(None, alias="projectTitle")
    funding_org_name: str | None = Field(None, alias="fundingOrgName")
    funding_org_long_name: str | None = Field(None, alias="fundingOrgLongName")
    lead_org_name: str | None = Field(None, alias="leadOrgName")
    lead_org_id: str | None = Field(None, alias="leadOrgId")
    lead_org_href: str | None = Field(None, alias="leadOrgHref")
    lead_org_ui_path: str | None = Field(None, alias="leadOrgUiPath")
    lead_org_region: str | None = Field(None, alias="leadOrgRegion")
    lead_org_role: str | None = Field(None, alias="leadOrgRole")
    lead_person_role: str | None = Field(None, alias="leadPersonRole")
    lead_person_id: str | None = Field(None, alias="leadPersonId")
    lead_person_name: V3PersonName | None = Field(None, alias="leadPersonName")
    lead_person_href: str | None = Field(None, alias="leadPersonHref")
    lead_person_ui_path: str | None = Field(None, alias="leadPersonUiPath")
    total_grant_value: float | None = Field(None, alias="totalGrantValue")
    start_date: datetime | None = Field(None, alias="startDate")
    end_date: datetime | None = Field(None, alias="endDate")
    project_status: str | None = Field(None, alias="projectStatus")
    grant_ref_number: str | None = Field(None, alias="grantRefNumber")
    finance_award_id: str | None = Field(None, alias="financeAwardId")
    grant_category: str | None = Field(None, alias="grantCategory")
    entity_link: V3EntityLink | None = Field(None, alias="entityLink")
    project_additional_data: V3ProjectAdditionalData | None = Field(
        None, alias="projectAdditionalData"
    )
    award_additional_data: V3AwardAdditionalData | None = Field(
        None, alias="awardAdditionalData"
    )
    classifications: SafeList[V3Classification] = Field(default_factory=list)
    participant_values: SafeList[V3ParticipantValue] = Field(
        default_factory=list, alias="participantValues"
    )
    links: SafeList[V3LinkListItem] = Field(default_factory=list)
    last_published_update_date: datetime | None = Field(
        None, alias="lastPublishedUpdateDate"
    )


class V3PublicationListItem(BaseModel):
    """Publication fields of an outcome list record (`publicationListItem`)."""

    model_config = ConfigDict(extra="allow")

    author: str | None = None
    publication_type: str | None = Field(None, alias="publicationType")
    journal: str | None = None
    publication_year: int | None = Field(None, alias="publicationYear")
    chapter: str | None = None


class V3PublicationDetail(BaseModel):
    """Publication fields of an outcome detail record (`publicationDetail`)."""

    model_config = ConfigDict(extra="allow")

    publisher: str | None = None
    doi: str | None = Field(None, alias="DOI")
    issn: str | None = Field(None, alias="ISSN")
    pmid: str | None = Field(None, alias="PMID")
    date_published: datetime | None = Field(None, alias="datePublished")
    volume_number: str | None = Field(None, alias="volumeNumber")
    issue_number: str | None = Field(None, alias="issueNumber")
    page_reference: str | None = Field(None, alias="pageReference")
    isbn: str | None = Field(None, alias="ISBN")
    edition: str | None = None
    second_author: str | None = Field(None, alias="secondAuthor")


class V3OutcomeCommon(BaseModel):
    """Fields every outcome detail record carries (`outcomeCommon`)."""

    model_config = ConfigDict(extra="allow")

    impact: str | None = None
    supporting_url: str | None = Field(None, alias="supportingURL")
    outcome_system: str | None = Field(None, alias="outcomeSystem")
    outcome_date: datetime | None = Field(None, alias="outcomeDate")
    last_published_update_date: datetime | None = Field(
        None, alias="lastPublishedUpdateDate"
    )


class V3ArtisticAndCreativeProductDetail(BaseModel):
    """Detail fields of an artistic or creative product outcome."""

    model_config = ConfigDict(extra="allow")

    type_of_art: str | None = Field(None, alias="typeOfArt")


class V3CollaborationDetail(BaseModel):
    """Detail fields of a collaboration outcome."""

    model_config = ConfigDict(extra="allow")

    org_id: str | None = Field(None, alias="orgId")
    org_name: str | None = Field(None, alias="orgName")
    child_org_id: str | None = Field(None, alias="childOrgId")
    child_org_name: str | None = Field(None, alias="childOrgName")
    start_date: datetime | None = Field(None, alias="startDate")
    end_date: datetime | None = Field(None, alias="endDate")
    country: str | None = None
    sector: str | None = None
    pi_contribution: str | None = Field(None, alias="piContribution")
    child_contribution: str | None = Field(None, alias="childContribution")


class V3DisseminationDetail(BaseModel):
    """Detail fields of a dissemination outcome."""

    model_config = ConfigDict(extra="allow")

    form_of_dissemination: str | None = Field(None, alias="formOfDissemination")
    type_of_presentation: str | None = Field(None, alias="typeOfPresentation")
    geographic_reach: str | None = Field(None, alias="geographicReach")
    primary_audience: str | None = Field(None, alias="primaryAudience")
    part_of_official_scheme: str | None = Field(None, alias="partOfOfficialScheme")
    years: str | None = None


class V3FurtherFundingDetail(BaseModel):
    """Detail fields of a further funding outcome."""

    model_config = ConfigDict(extra="allow")

    amount: float | None = None
    currency_code: str | None = Field(None, alias="currencyCode")
    currency_locale: str | None = Field(None, alias="currencyLocale")
    currency_country: str | None = Field(None, alias="currencyCountry")
    funding_org_name: str | None = Field(None, alias="fundingOrgName")
    funding_reference: str | None = Field(None, alias="fundingReference")
    child_org_id: str | None = Field(None, alias="childOrgId")
    child_org_name: str | None = Field(None, alias="childOrgName")
    start_date: datetime | None = Field(None, alias="startDate")
    end_date: datetime | None = Field(None, alias="endDate")
    country: str | None = None
    sector: str | None = None


class V3ImpactSummaryDetail(BaseModel):
    """Detail fields of an impact summary outcome."""

    model_config = ConfigDict(extra="allow")

    sector: str | None = None
    impact_summary_types: str | None = Field(None, alias="impactSummaryTypes")


class V3IntellectualPropertyDetail(BaseModel):
    """Detail fields of an intellectual property outcome."""

    model_config = ConfigDict(extra="allow")

    ip_protection: str | None = Field(None, alias="ipProtection")
    patent_id: str | None = Field(None, alias="patentId")
    licensed_ind: str | None = Field(None, alias="licensedInd")


class V3KeyFindingDetail(BaseModel):
    """Detail fields of a key finding outcome."""

    model_config = ConfigDict(extra="allow")

    exploitation_pathways: str | None = Field(None, alias="exploitationPathways")
    sectors: str | None = None


class V3PolicyInfluenceDetail(BaseModel):
    """Detail fields of a policy influence outcome."""

    model_config = ConfigDict(extra="allow")

    geographic_reach: str | None = Field(None, alias="geographicReach")
    type_of_influence: str | None = Field(None, alias="typeOfInfluence")


class V3ProductDetail(BaseModel):
    """Detail fields of a product outcome."""

    model_config = ConfigDict(extra="allow")

    product_type: str | None = Field(None, alias="productType")
    development_status: str | None = Field(None, alias="developmentStatus")
    clinical_trial_ind: str | None = Field(None, alias="clinicalTrialInd")
    current_stage_of_development: str | None = Field(
        None, alias="currentStageOfDevelopment"
    )
    ukcrn_isctn_id: str | None = Field(None, alias="UKCRNISCTNId")


class V3ResearchDatabaseAndModelDetail(BaseModel):
    """Detail fields of a research database and model outcome."""

    model_config = ConfigDict(extra="allow")

    type_of_material: str | None = Field(None, alias="typeOfMaterial")
    provided_to_others: str | None = Field(None, alias="providedToOthers")


class V3ResearchMaterialDetail(BaseModel):
    """Detail fields of a research material outcome."""

    model_config = ConfigDict(extra="allow")

    type_of_material: str | None = Field(None, alias="typeOfMaterial")
    provided_to_others: str | None = Field(None, alias="providedToOthers")


class V3SoftwareAndTechnicalProductDetail(BaseModel):
    """Detail fields of a software and technical product outcome."""

    model_config = ConfigDict(extra="allow")

    type_of_tech_product: str | None = Field(None, alias="typeOfTechProduct")
    software_open_source: str | None = Field(None, alias="softwareOpenSource")


class V3SpinOutDetail(BaseModel):
    """Detail fields of a spin-out outcome."""

    model_config = ConfigDict(extra="allow")

    org_id: str | None = Field(None, alias="orgId")
    org_name: str | None = Field(None, alias="orgName")
    ch_reg_number: str | None = Field(None, alias="chRegNumber")
    no_of_employees: str | None = Field(None, alias="noOfEmployees")
    location: str | None = None


class V3Outcome(BaseModel):
    """One outcome of the GTR-3 API.

    Search records carry the identity fields plus, for publications, the
    publication list and detail fields. `get()` merges the detail envelope,
    so the model also carries the award of the outcome, its common detail
    fields, and the type-specific detail block (all optional).
    """

    model_config = ConfigDict(extra="allow")

    id: str | None = None
    href: str | None = None
    ui_path: str | None = Field(None, alias="uiPath")
    type: str | None = None
    title: str | None = None
    description: str | None = None
    funding_org_name: str | None = Field(None, alias="fundingOrgName")
    funding_org_long_name: str | None = Field(None, alias="fundingOrgLongName")
    ext_id: V3ExtId | None = Field(None, alias="extId")
    publication_list_item: V3PublicationListItem | None = Field(
        None, alias="publicationListItem"
    )
    publication_detail: V3PublicationDetail | None = Field(
        None, alias="publicationDetail"
    )
    award: V3Award | None = None
    award_abstract_text: str | None = Field(None, alias="awardAbstractText")
    award_id: str | None = Field(None, alias="awardId")
    grant_ref_number: str | None = Field(None, alias="grantRefNumber")
    outcome_common: V3OutcomeCommon | None = Field(None, alias="outcomeCommon")
    artistic_and_creative_product_detail: V3ArtisticAndCreativeProductDetail | None = (
        Field(None, alias="artisticAndCreativeProductDetail")
    )
    collaboration_detail: V3CollaborationDetail | None = Field(
        None, alias="collaborationDetail"
    )
    dissemination_detail: V3DisseminationDetail | None = Field(
        None, alias="disseminationDetail"
    )
    further_funding_detail: V3FurtherFundingDetail | None = Field(
        None, alias="furtherFundingDetail"
    )
    impact_summary_detail: V3ImpactSummaryDetail | None = Field(
        None, alias="impactSummaryDetail"
    )
    intellectual_property_detail: V3IntellectualPropertyDetail | None = Field(
        None, alias="intellectualPropertyDetail"
    )
    key_finding_detail: V3KeyFindingDetail | None = Field(
        None, alias="keyFindingDetail"
    )
    policy_influence_detail: V3PolicyInfluenceDetail | None = Field(
        None, alias="policyInfluenceDetail"
    )
    product_detail: V3ProductDetail | None = Field(None, alias="productDetail")
    research_database_and_model_detail: V3ResearchDatabaseAndModelDetail | None = Field(
        None, alias="researchDatabaseAndModelDetail"
    )
    research_material_detail: V3ResearchMaterialDetail | None = Field(
        None, alias="researchMaterialDetail"
    )
    software_and_technical_product_detail: (
        V3SoftwareAndTechnicalProductDetail | None
    ) = Field(None, alias="softwareAndTechnicalProductDetail")
    spin_out_detail: V3SpinOutDetail | None = Field(None, alias="spinOutDetail")


class V3Paging(BaseModel):
    """The paging block of a list envelope (`paging`)."""

    model_config = ConfigDict(extra="allow")

    page: int | None = None
    size: int | None = None
    total_pages: int | None = Field(None, alias="totalPages")
    total_size: int | None = Field(None, alias="totalSize")


class V3Total(BaseModel):
    """One entity total of a list envelope (`totals`)."""

    model_config = ConfigDict(extra="allow")

    entity: str | None = None
    count: int | None = None


class V3FacetValue(BaseModel):
    """One value with record count inside a facet (`values`)."""

    model_config = ConfigDict(extra="allow")

    value: str | None = None
    count: int | None = None


class V3FacetValues(BaseModel):
    """One facet with its values of a list envelope (`facets`)."""

    model_config = ConfigDict(extra="allow")

    facet_name: str | None = Field(None, alias="facetName")
    type: str | None = None
    values: SafeList[V3FacetValue] = Field(default_factory=list)


class V3Common(BaseModel):
    """Fields common to every GTR-3 response (`common`)."""

    model_config = ConfigDict(extra="allow")

    last_data_refresh_date: datetime | None = Field(None, alias="lastDataRefreshDate")


class V3MetadataValue(BaseModel):
    """The typed value of a metadata item (`value`)."""

    model_config = ConfigDict(extra="allow")

    value_string: str | None = Field(None, alias="valueString")
    value_number: float | None = Field(None, alias="valueNumber")
    value_integer: int | None = Field(None, alias="valueInteger")
    value_unit: str | None = Field(None, alias="valueUnit")


class V3MetadataItem(BaseModel):
    """One name and value pair of the GTR-3 metadata."""

    model_config = ConfigDict(extra="allow")

    name: str | None = None
    label: str | None = None
    group: str | None = None
    type: str | None = None
    updated_date: datetime | None = Field(None, alias="updatedDate")
    value: V3MetadataValue | None = None


class V3Metadata(BaseModel):
    """The metadata describing the current GTR-3 dataset."""

    model_config = ConfigDict(extra="allow")

    items: SafeList[V3MetadataItem] = Field(default_factory=list)


class V3MetadataResponse(BaseModel):
    """The envelope of the `/gtrmetadata` route."""

    model_config = ConfigDict(extra="allow")

    metadata: V3Metadata | None = None


class V3AwardOutcomes(BaseModel):
    """The response of the `/awards/{id}/outcomes` route.

    `award` carries the award record and `outcome_details` one detail record
    per outcome of the award.
    """

    model_config = ConfigDict(extra="allow")

    award: V3Award | None = None
    outcome_details: SafeList[V3Outcome] = Field(
        default_factory=list, alias="outcomeDetails"
    )
    common: V3Common | None = None


V3Award.model_rebuild()


__all__ = [
    "V3ArtisticAndCreativeProductDetail",
    "V3Award",
    "V3AwardAdditionalData",
    "V3AwardOutcomes",
    "V3Classification",
    "V3CollaborationDetail",
    "V3Common",
    "V3DisseminationDetail",
    "V3EntityLink",
    "V3ExtId",
    "V3FacetValue",
    "V3FacetValues",
    "V3FurtherFundingDetail",
    "V3ImpactSummaryDetail",
    "V3IntellectualPropertyDetail",
    "V3KeyFindingDetail",
    "V3LinkListItem",
    "V3Metadata",
    "V3MetadataItem",
    "V3MetadataValue",
    "V3MetadataResponse",
    "V3Organisation",
    "V3Outcome",
    "V3OutcomeCommon",
    "V3ParticipantValue",
    "V3Paging",
    "V3Person",
    "V3PersonName",
    "V3PolicyInfluenceDetail",
    "V3ProductDetail",
    "V3ProjectAdditionalData",
    "V3PublicationDetail",
    "V3PublicationListItem",
    "V3ResearchDatabaseAndModelDetail",
    "V3ResearchMaterialDetail",
    "V3SoftwareAndTechnicalProductDetail",
    "V3SpinOutDetail",
    "V3Total",
]

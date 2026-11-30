"""Pydantic models for ClinicalTrials.gov study records.

Generated from the ClinicalTrials.gov OpenAPI 3.0 document (https://clinicaltrials.gov/api/oas/v2); hand-tune in place, do not re-run a generator."""

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList, SafeStr


class EventStats(BaseModel):
    """Event counts for one group."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    group_id: SafeStr | None = Field(default=None, alias="groupId")
    num_events: int | None = Field(default=None, alias="numEvents")
    num_affected: int | None = Field(default=None, alias="numAffected")
    num_at_risk: int | None = Field(default=None, alias="numAtRisk")


class AdverseEvent(BaseModel):
    """One reported adverse event."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    term: SafeStr | None = None
    organ_system: SafeStr | None = Field(default=None, alias="organSystem")
    source_vocabulary: SafeStr | None = Field(default=None, alias="sourceVocabulary")
    assessment_type: SafeStr | None = Field(default=None, alias="assessmentType")
    notes: SafeStr | None = None
    stats: SafeList[EventStats] = Field(default_factory=list)


class EventGroup(BaseModel):
    """One adverse-event reporting group."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: SafeStr | None = None
    title: SafeStr | None = None
    description: SafeStr | None = None
    deaths_num_affected: int | None = Field(default=None, alias="deathsNumAffected")
    deaths_num_at_risk: int | None = Field(default=None, alias="deathsNumAtRisk")
    serious_num_affected: int | None = Field(default=None, alias="seriousNumAffected")
    serious_num_at_risk: int | None = Field(default=None, alias="seriousNumAtRisk")
    other_num_affected: int | None = Field(default=None, alias="otherNumAffected")
    other_num_at_risk: int | None = Field(default=None, alias="otherNumAtRisk")


class AdverseEventsModule(BaseModel):
    """Adverse events module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    frequency_threshold: SafeStr | None = Field(
        default=None, alias="frequencyThreshold"
    )
    time_frame: SafeStr | None = Field(default=None, alias="timeFrame")
    description: SafeStr | None = None
    all_cause_mortality_comment: SafeStr | None = Field(
        default=None, alias="allCauseMortalityComment"
    )
    event_groups: SafeList[EventGroup] = Field(
        default_factory=list, alias="eventGroups"
    )
    serious_events: SafeList[AdverseEvent] = Field(
        default_factory=list, alias="seriousEvents"
    )
    other_events: SafeList[AdverseEvent] = Field(
        default_factory=list, alias="otherEvents"
    )


class UnpostedEvent(BaseModel):
    """An unposted event of an adverse events module."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    type: SafeStr | None = None
    date: SafeStr | None = None
    date_unknown: bool | None = Field(default=None, alias="dateUnknown")


class UnpostedAnnotation(BaseModel):
    """An unposted annotation of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    unposted_responsible_party: SafeStr | None = Field(
        default=None, alias="unpostedResponsibleParty"
    )
    unposted_events: SafeList[UnpostedEvent] = Field(
        default_factory=list, alias="unpostedEvents"
    )


class ViolationEvent(BaseModel):
    """A violation event of an adverse events module."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    type: SafeStr | None = None
    description: SafeStr | None = None
    creation_date: SafeStr | None = Field(default=None, alias="creationDate")
    issued_date: SafeStr | None = Field(default=None, alias="issuedDate")
    release_date: SafeStr | None = Field(default=None, alias="releaseDate")
    posted_date: SafeStr | None = Field(default=None, alias="postedDate")


class ViolationAnnotation(BaseModel):
    """A violation annotation of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    violation_events: SafeList[ViolationEvent] = Field(
        default_factory=list, alias="violationEvents"
    )


class AnnotationModule(BaseModel):
    """Annotation module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    unposted_annotation: UnpostedAnnotation | None = Field(
        default=None, alias="unpostedAnnotation"
    )
    violation_annotation: ViolationAnnotation | None = Field(
        default=None, alias="violationAnnotation"
    )


class AnnotationSection(BaseModel):
    """The annotation section of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    annotation_module: AnnotationModule | None = Field(
        default=None, alias="annotationModule"
    )


class ArmGroup(BaseModel):
    """One arm group of a study."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    label: SafeStr | None = None
    type: SafeStr | None = None
    description: SafeStr | None = None
    intervention_names: SafeList[str] = Field(
        default_factory=list, alias="interventionNames"
    )


class Intervention(BaseModel):
    """One intervention of a study."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    type: SafeStr | None = None
    name: SafeStr | None = None
    description: SafeStr | None = None
    arm_group_labels: SafeList[str] = Field(
        default_factory=list, alias="armGroupLabels"
    )
    other_names: SafeList[str] = Field(default_factory=list, alias="otherNames")


class ArmsInterventionsModule(BaseModel):
    """Arms interventions module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    arm_groups: SafeList[ArmGroup] = Field(default_factory=list, alias="armGroups")
    interventions: SafeList[Intervention] = Field(default_factory=list)


class AvailIpd(BaseModel):
    """One available individual participant data (IPD) set."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: SafeStr | None = None
    type: SafeStr | None = None
    url: SafeStr | None = None
    comment: SafeStr | None = None


class DenomCount(BaseModel):
    """One denominator count."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    group_id: SafeStr | None = Field(default=None, alias="groupId")
    value: SafeStr | None = None


class Denom(BaseModel):
    """One denominator."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    units: SafeStr | None = None
    counts: SafeList[DenomCount] = Field(default_factory=list)


class Measurement(BaseModel):
    """One outcome measurement."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    group_id: SafeStr | None = Field(default=None, alias="groupId")
    value: SafeStr | None = None
    spread: SafeStr | None = None
    lower_limit: SafeStr | None = Field(default=None, alias="lowerLimit")
    upper_limit: SafeStr | None = Field(default=None, alias="upperLimit")
    comment: SafeStr | None = None


class MeasureCategory(BaseModel):
    """One category of an outcome measure."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    title: SafeStr | None = None
    measurements: SafeList[Measurement] = Field(default_factory=list)


class MeasureClass(BaseModel):
    """One class of an outcome measure."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    title: SafeStr | None = None
    denoms: SafeList[Denom] = Field(default_factory=list)
    categories: SafeList[MeasureCategory] = Field(default_factory=list)


class BaselineMeasure(BaseModel):
    """One baseline characteristic measure."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    title: SafeStr | None = None
    description: SafeStr | None = None
    population_description: SafeStr | None = Field(
        default=None, alias="populationDescription"
    )
    param_type: SafeStr | None = Field(default=None, alias="paramType")
    dispersion_type: SafeStr | None = Field(default=None, alias="dispersionType")
    unit_of_measure: SafeStr | None = Field(default=None, alias="unitOfMeasure")
    calculate_pct: bool | None = Field(default=None, alias="calculatePct")
    denom_units_selected: SafeStr | None = Field(
        default=None, alias="denomUnitsSelected"
    )
    denoms: SafeList[Denom] = Field(default_factory=list)
    classes: SafeList[MeasureClass] = Field(default_factory=list)


class MeasureGroup(BaseModel):
    """One group of an outcome measure."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: SafeStr | None = None
    title: SafeStr | None = None
    description: SafeStr | None = None


class BaselineCharacteristicsModule(BaseModel):
    """Baseline characteristics module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    population_description: SafeStr | None = Field(
        default=None, alias="populationDescription"
    )
    type_units_analyzed: SafeStr | None = Field(default=None, alias="typeUnitsAnalyzed")
    groups: SafeList[MeasureGroup] = Field(default_factory=list)
    denoms: SafeList[Denom] = Field(default_factory=list)
    measures: SafeList[BaselineMeasure] = Field(default_factory=list)


class BioSpec(BaseModel):
    """Biologic specimen retention data."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    retention: SafeStr | None = None
    description: SafeStr | None = None


class BrowseBranch(BaseModel):
    """Browse branch of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    abbrev: SafeStr | None = None
    name: SafeStr | None = None


class BrowseLeaf(BaseModel):
    """Browse leaf of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: SafeStr | None = None
    name: SafeStr | None = None
    as_found: SafeStr | None = Field(default=None, alias="asFound")
    relevance: SafeStr | None = None


class Mesh(BaseModel):
    """A MeSH term attached to a study."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: SafeStr | None = None
    term: SafeStr | None = None


class BrowseModule(BaseModel):
    """Browse module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    meshes: SafeList[Mesh] = Field(default_factory=list)
    ancestors: SafeList[Mesh] = Field(default_factory=list)
    browse_leaves: SafeList[BrowseLeaf] = Field(
        default_factory=list, alias="browseLeaves"
    )
    browse_branches: SafeList[BrowseBranch] = Field(
        default_factory=list, alias="browseBranches"
    )


class CertainAgreement(BaseModel):
    """Certain agreement details of a study."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    pi_sponsor_employee: bool | None = Field(default=None, alias="piSponsorEmployee")
    restriction_type: SafeStr | None = Field(default=None, alias="restrictionType")
    restrictive_agreement: bool | None = Field(
        default=None, alias="restrictiveAgreement"
    )
    other_details: SafeStr | None = Field(default=None, alias="otherDetails")


class ConditionsModule(BaseModel):
    """Conditions module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    conditions: SafeList[str] = Field(default_factory=list)
    keywords: SafeList[str] = Field(default_factory=list)


class Contact(BaseModel):
    """One study contact."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    name: SafeStr | None = None
    role: SafeStr | None = None
    phone: SafeStr | None = None
    phone_ext: SafeStr | None = Field(default=None, alias="phoneExt")
    email: SafeStr | None = None


class GeoPoint(BaseModel):
    """A geographic point."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    lat: float | None = None
    lon: float | None = None


class Location(BaseModel):
    """One study location."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    facility: SafeStr | None = None
    status: SafeStr | None = None
    city: SafeStr | None = None
    state: SafeStr | None = None
    zip: SafeStr | None = None
    country: SafeStr | None = None
    contacts: SafeList[Contact] = Field(default_factory=list)
    geo_point: GeoPoint | None = Field(default=None, alias="geoPoint")


class Official(BaseModel):
    """One study official."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    name: SafeStr | None = None
    affiliation: SafeStr | None = None
    role: SafeStr | None = None


class ContactsLocationsModule(BaseModel):
    """Contacts locations module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    central_contacts: SafeList[Contact] = Field(
        default_factory=list, alias="centralContacts"
    )
    overall_officials: SafeList[Official] = Field(
        default_factory=list, alias="overallOfficials"
    )
    locations: SafeList[Location] = Field(default_factory=list)


class DateStruct(BaseModel):
    """A fully dated value with its type."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    date: SafeStr | None = None
    type: SafeStr | None = None


class FirstMcpInfo(BaseModel):
    """First mean completion percentage info."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    post_date_struct: DateStruct | None = Field(default=None, alias="postDateStruct")


class SubmissionInfo(BaseModel):
    """Submission tracking of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    release_date: SafeStr | None = Field(default=None, alias="releaseDate")
    unrelease_date: SafeStr | None = Field(default=None, alias="unreleaseDate")
    unrelease_date_unknown: bool | None = Field(
        default=None, alias="unreleaseDateUnknown"
    )
    reset_date: SafeStr | None = Field(default=None, alias="resetDate")
    mcp_release_n: int | None = Field(default=None, alias="mcpReleaseN")


class SubmissionTracking(BaseModel):
    """Submission tracking of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    estimated_results_first_submit_date: SafeStr | None = Field(
        default=None, alias="estimatedResultsFirstSubmitDate"
    )
    first_mcp_info: FirstMcpInfo | None = Field(default=None, alias="firstMcpInfo")
    submission_infos: SafeList[SubmissionInfo] = Field(
        default_factory=list, alias="submissionInfos"
    )


class MiscInfoModule(BaseModel):
    """Misc info module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    version_holder: SafeStr | None = Field(default=None, alias="versionHolder")
    removed_countries: SafeList[str] = Field(
        default_factory=list, alias="removedCountries"
    )
    submission_tracking: SubmissionTracking | None = Field(
        default=None, alias="submissionTracking"
    )


class DerivedSection(BaseModel):
    """The derived section of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    misc_info_module: MiscInfoModule | None = Field(
        default=None, alias="miscInfoModule"
    )
    condition_browse_module: BrowseModule | None = Field(
        default=None, alias="conditionBrowseModule"
    )
    intervention_browse_module: BrowseModule | None = Field(
        default=None, alias="interventionBrowseModule"
    )


class DescriptionModule(BaseModel):
    """Description module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    brief_summary: SafeStr | None = Field(default=None, alias="briefSummary")
    detailed_description: SafeStr | None = Field(
        default=None, alias="detailedDescription"
    )


class MaskingBlock(BaseModel):
    """One masking block of a study design."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    masking: SafeStr | None = None
    masking_description: SafeStr | None = Field(
        default=None, alias="maskingDescription"
    )
    who_masked: SafeList[str] = Field(default_factory=list, alias="whoMasked")


class DesignInfo(BaseModel):
    """Study design details."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    allocation: SafeStr | None = None
    intervention_model: SafeStr | None = Field(default=None, alias="interventionModel")
    intervention_model_description: SafeStr | None = Field(
        default=None, alias="interventionModelDescription"
    )
    primary_purpose: SafeStr | None = Field(default=None, alias="primaryPurpose")
    observational_model: SafeStr | None = Field(
        default=None, alias="observationalModel"
    )
    time_perspective: SafeStr | None = Field(default=None, alias="timePerspective")
    masking_info: MaskingBlock | None = Field(default=None, alias="maskingInfo")


class EnrollmentInfo(BaseModel):
    """Enrollment info of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    count: int | None = None
    type: SafeStr | None = None


class ExpandedAccessTypes(BaseModel):
    """Expanded access types of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    individual: bool | None = None
    intermediate: bool | None = None
    treatment: bool | None = None


class DesignModule(BaseModel):
    """The design module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    study_type: SafeStr | None = Field(default=None, alias="studyType")
    n_ptrs_to_this_exp_acc_nct_id: int | None = Field(
        default=None, alias="nPtrsToThisExpAccNctId"
    )
    expanded_access_types: ExpandedAccessTypes | None = Field(
        default=None, alias="expandedAccessTypes"
    )
    patient_registry: bool | None = Field(default=None, alias="patientRegistry")
    target_duration: SafeStr | None = Field(default=None, alias="targetDuration")
    phases: SafeList[str] = Field(default_factory=list)
    design_info: DesignInfo | None = Field(default=None, alias="designInfo")
    bio_spec: BioSpec | None = Field(default=None, alias="bioSpec")
    enrollment_info: EnrollmentInfo | None = Field(default=None, alias="enrollmentInfo")


class LargeDoc(BaseModel):
    """One large document of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    type_abbrev: SafeStr | None = Field(default=None, alias="typeAbbrev")
    has_protocol: bool | None = Field(default=None, alias="hasProtocol")
    has_sap: bool | None = Field(default=None, alias="hasSap")
    has_icf: bool | None = Field(default=None, alias="hasIcf")
    label: SafeStr | None = None
    date: SafeStr | None = None
    upload_date: SafeStr | None = Field(default=None, alias="uploadDate")
    filename: SafeStr | None = None
    size: int | None = None


class LargeDocumentModule(BaseModel):
    """The large document module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    no_sap: bool | None = Field(default=None, alias="noSap")
    large_docs: SafeList[LargeDoc] = Field(default_factory=list, alias="largeDocs")


class DocumentSection(BaseModel):
    """The document section of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    large_document_module: LargeDocumentModule | None = Field(
        default=None, alias="largeDocumentModule"
    )


class FlowStats(BaseModel):
    """Flow counts for one period."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    group_id: SafeStr | None = Field(default=None, alias="groupId")
    comment: SafeStr | None = None
    num_subjects: SafeStr | None = Field(default=None, alias="numSubjects")
    num_units: SafeStr | None = Field(default=None, alias="numUnits")


class DropWithdraw(BaseModel):
    """One drop or withdrawal reason count."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    type: SafeStr | None = None
    comment: SafeStr | None = None
    reasons: SafeList[FlowStats] = Field(default_factory=list)


class EligibilityModule(BaseModel):
    """Eligibility module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    eligibility_criteria: SafeStr | None = Field(
        default=None, alias="eligibilityCriteria"
    )
    healthy_volunteers: bool | None = Field(default=None, alias="healthyVolunteers")
    sex: SafeStr | None = None
    gender_based: bool | None = Field(default=None, alias="genderBased")
    gender_description: SafeStr | None = Field(default=None, alias="genderDescription")
    minimum_age: SafeStr | None = Field(default=None, alias="minimumAge")
    maximum_age: SafeStr | None = Field(default=None, alias="maximumAge")
    std_ages: SafeList[str] = Field(default_factory=list, alias="stdAges")
    study_population: SafeStr | None = Field(default=None, alias="studyPopulation")
    sampling_method: SafeStr | None = Field(default=None, alias="samplingMethod")


class ExpandedAccessInfo(BaseModel):
    """Expanded access info of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    has_expanded_access: bool | None = Field(default=None, alias="hasExpandedAccess")
    nct_id: SafeStr | None = Field(default=None, alias="nctId")
    status_for_nct_id: SafeStr | None = Field(default=None, alias="statusForNctId")


class FlowGroup(BaseModel):
    """One participant flow group."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: SafeStr | None = None
    title: SafeStr | None = None
    description: SafeStr | None = None


class FlowMilestone(BaseModel):
    """One participant flow milestone."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    type: SafeStr | None = None
    comment: SafeStr | None = None
    achievements: SafeList[FlowStats] = Field(default_factory=list)


class FlowPeriod(BaseModel):
    """One participant flow period."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    title: SafeStr | None = None
    milestones: SafeList[FlowMilestone] = Field(default_factory=list)
    drop_withdraws: SafeList[DropWithdraw] = Field(
        default_factory=list, alias="dropWithdraws"
    )


class OrgStudyIdInfo(BaseModel):
    """Org study Id info of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: SafeStr | None = None
    type: SafeStr | None = None
    link: SafeStr | None = None


class Organization(BaseModel):
    """The organization responsible for a study."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    full_name: SafeStr | None = Field(default=None, alias="fullName")
    class_: SafeStr | None = Field(default=None, alias="class")


class SecondaryIdInfo(BaseModel):
    """Secondary Id info of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: SafeStr | None = None
    type: SafeStr | None = None
    domain: SafeStr | None = None
    link: SafeStr | None = None


class IdentificationModule(BaseModel):
    """Identification module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    nct_id: SafeStr | None = Field(default=None, alias="nctId")
    nct_id_aliases: SafeList[str] = Field(default_factory=list, alias="nctIdAliases")
    org_study_id_info: OrgStudyIdInfo | None = Field(
        default=None, alias="orgStudyIdInfo"
    )
    secondary_id_infos: SafeList[SecondaryIdInfo] = Field(
        default_factory=list, alias="secondaryIdInfos"
    )
    brief_title: SafeStr | None = Field(default=None, alias="briefTitle")
    official_title: SafeStr | None = Field(default=None, alias="officialTitle")
    acronym: SafeStr | None = None
    organization: Organization | None = None


class IpdSharingStatementModule(BaseModel):
    """Ipd sharing statement module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    ipd_sharing: SafeStr | None = Field(default=None, alias="ipdSharing")
    description: SafeStr | None = None
    info_types: SafeList[str] = Field(default_factory=list, alias="infoTypes")
    time_frame: SafeStr | None = Field(default=None, alias="timeFrame")
    access_criteria: SafeStr | None = Field(default=None, alias="accessCriteria")
    url: SafeStr | None = None


class LimitationsAndCaveats(BaseModel):
    """Limitations and caveats of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    description: SafeStr | None = None


class MeasureAnalysis(BaseModel):
    """One analysis of an outcome measure."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    param_type: SafeStr | None = Field(default=None, alias="paramType")
    param_value: SafeStr | None = Field(default=None, alias="paramValue")
    dispersion_type: SafeStr | None = Field(default=None, alias="dispersionType")
    dispersion_value: SafeStr | None = Field(default=None, alias="dispersionValue")
    statistical_method: SafeStr | None = Field(default=None, alias="statisticalMethod")
    statistical_comment: SafeStr | None = Field(
        default=None, alias="statisticalComment"
    )
    p_value: SafeStr | None = Field(default=None, alias="pValue")
    p_value_comment: SafeStr | None = Field(default=None, alias="pValueComment")
    ci_num_sides: SafeStr | None = Field(default=None, alias="ciNumSides")
    ci_pct_value: SafeStr | None = Field(default=None, alias="ciPctValue")
    ci_lower_limit: SafeStr | None = Field(default=None, alias="ciLowerLimit")
    ci_upper_limit: SafeStr | None = Field(default=None, alias="ciUpperLimit")
    ci_lower_limit_comment: SafeStr | None = Field(
        default=None, alias="ciLowerLimitComment"
    )
    ci_upper_limit_comment: SafeStr | None = Field(
        default=None, alias="ciUpperLimitComment"
    )
    estimate_comment: SafeStr | None = Field(default=None, alias="estimateComment")
    tested_non_inferiority: bool | None = Field(
        default=None, alias="testedNonInferiority"
    )
    non_inferiority_type: SafeStr | None = Field(
        default=None, alias="nonInferiorityType"
    )
    non_inferiority_comment: SafeStr | None = Field(
        default=None, alias="nonInferiorityComment"
    )
    other_analysis_description: SafeStr | None = Field(
        default=None, alias="otherAnalysisDescription"
    )
    group_description: SafeStr | None = Field(default=None, alias="groupDescription")
    group_ids: SafeList[str] = Field(default_factory=list, alias="groupIds")


class PointOfContact(BaseModel):
    """Point of contact of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    title: SafeStr | None = None
    organization: SafeStr | None = None
    email: SafeStr | None = None
    phone: SafeStr | None = None
    phone_ext: SafeStr | None = Field(default=None, alias="phoneExt")


class MoreInfoModule(BaseModel):
    """More info module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    limitations_and_caveats: LimitationsAndCaveats | None = Field(
        default=None, alias="limitationsAndCaveats"
    )
    certain_agreement: CertainAgreement | None = Field(
        default=None, alias="certainAgreement"
    )
    point_of_contact: PointOfContact | None = Field(
        default=None, alias="pointOfContact"
    )


class Outcome(BaseModel):
    """The outcomes module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    measure: SafeStr | None = None
    description: SafeStr | None = None
    time_frame: SafeStr | None = Field(default=None, alias="timeFrame")


class OutcomeMeasure(BaseModel):
    """One outcome measure of a study."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    type: SafeStr | None = None
    title: SafeStr | None = None
    description: SafeStr | None = None
    population_description: SafeStr | None = Field(
        default=None, alias="populationDescription"
    )
    reporting_status: SafeStr | None = Field(default=None, alias="reportingStatus")
    anticipated_posting_date: SafeStr | None = Field(
        default=None, alias="anticipatedPostingDate"
    )
    param_type: SafeStr | None = Field(default=None, alias="paramType")
    dispersion_type: SafeStr | None = Field(default=None, alias="dispersionType")
    unit_of_measure: SafeStr | None = Field(default=None, alias="unitOfMeasure")
    calculate_pct: bool | None = Field(default=None, alias="calculatePct")
    time_frame: SafeStr | None = Field(default=None, alias="timeFrame")
    type_units_analyzed: SafeStr | None = Field(default=None, alias="typeUnitsAnalyzed")
    denom_units_selected: SafeStr | None = Field(
        default=None, alias="denomUnitsSelected"
    )
    groups: SafeList[MeasureGroup] = Field(default_factory=list)
    denoms: SafeList[Denom] = Field(default_factory=list)
    classes: SafeList[MeasureClass] = Field(default_factory=list)
    analyses: SafeList[MeasureAnalysis] = Field(default_factory=list)


class OutcomeMeasuresModule(BaseModel):
    """Outcome measures module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    outcome_measures: SafeList[OutcomeMeasure] = Field(
        default_factory=list, alias="outcomeMeasures"
    )


class OutcomesModule(BaseModel):
    """Outcomes module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    primary_outcomes: SafeList[Outcome] = Field(
        default_factory=list, alias="primaryOutcomes"
    )
    secondary_outcomes: SafeList[Outcome] = Field(
        default_factory=list, alias="secondaryOutcomes"
    )
    other_outcomes: SafeList[Outcome] = Field(
        default_factory=list, alias="otherOutcomes"
    )


class OversightModule(BaseModel):
    """Oversight module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    oversight_has_dmc: bool | None = Field(default=None, alias="oversightHasDmc")
    is_fda_regulated_drug: bool | None = Field(default=None, alias="isFdaRegulatedDrug")
    is_fda_regulated_device: bool | None = Field(
        default=None, alias="isFdaRegulatedDevice"
    )
    is_unapproved_device: bool | None = Field(default=None, alias="isUnapprovedDevice")
    is_ppsd: bool | None = Field(default=None, alias="isPpsd")
    is_us_export: bool | None = Field(default=None, alias="isUsExport")
    fdaaa801_violation: bool | None = Field(default=None, alias="fdaaa801Violation")


class PartialDateStruct(BaseModel):
    """A partially dated value with its type."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    date: SafeStr | None = None
    type: SafeStr | None = None


class ParticipantFlowModule(BaseModel):
    """Participant flow module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    pre_assignment_details: SafeStr | None = Field(
        default=None, alias="preAssignmentDetails"
    )
    recruitment_details: SafeStr | None = Field(
        default=None, alias="recruitmentDetails"
    )
    type_units_analyzed: SafeStr | None = Field(default=None, alias="typeUnitsAnalyzed")
    groups: SafeList[FlowGroup] = Field(default_factory=list)
    periods: SafeList[FlowPeriod] = Field(default_factory=list)


class Retraction(BaseModel):
    """Retraction details of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    pmid: SafeStr | None = None
    source: SafeStr | None = None


class Reference(BaseModel):
    """One citation reference."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    pmid: SafeStr | None = None
    type: SafeStr | None = None
    citation: SafeStr | None = None
    retractions: SafeList[Retraction] = Field(default_factory=list)


class SeeAlsoLink(BaseModel):
    """A see-also link of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    label: SafeStr | None = None
    url: SafeStr | None = None


class ReferencesModule(BaseModel):
    """References module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    references: SafeList[Reference] = Field(default_factory=list)
    see_also_links: SafeList[SeeAlsoLink] = Field(
        default_factory=list, alias="seeAlsoLinks"
    )
    avail_ipds: SafeList[AvailIpd] = Field(default_factory=list, alias="availIpds")


class ResponsibleParty(BaseModel):
    """One responsible party of a study."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    type: SafeStr | None = None
    investigator_full_name: SafeStr | None = Field(
        default=None, alias="investigatorFullName"
    )
    investigator_title: SafeStr | None = Field(default=None, alias="investigatorTitle")
    investigator_affiliation: SafeStr | None = Field(
        default=None, alias="investigatorAffiliation"
    )
    old_name_title: SafeStr | None = Field(default=None, alias="oldNameTitle")
    old_organization: SafeStr | None = Field(default=None, alias="oldOrganization")


class Sponsor(BaseModel):
    """A study sponsor or collaborator."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    name: SafeStr | None = None
    class_: SafeStr | None = Field(default=None, alias="class")


class SponsorCollaboratorsModule(BaseModel):
    """Sponsor collaborators module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    responsible_party: ResponsibleParty | None = Field(
        default=None, alias="responsibleParty"
    )
    lead_sponsor: Sponsor | None = Field(default=None, alias="leadSponsor")
    collaborators: SafeList[Sponsor] = Field(default_factory=list)


class StatusModule(BaseModel):
    """Status module of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    status_verified_date: SafeStr | None = Field(
        default=None, alias="statusVerifiedDate"
    )
    overall_status: SafeStr | None = Field(default=None, alias="overallStatus")
    last_known_status: SafeStr | None = Field(default=None, alias="lastKnownStatus")
    delayed_posting: bool | None = Field(default=None, alias="delayedPosting")
    why_stopped: SafeStr | None = Field(default=None, alias="whyStopped")
    expanded_access_info: ExpandedAccessInfo | None = Field(
        default=None, alias="expandedAccessInfo"
    )
    start_date_struct: PartialDateStruct | None = Field(
        default=None, alias="startDateStruct"
    )
    primary_completion_date_struct: PartialDateStruct | None = Field(
        default=None, alias="primaryCompletionDateStruct"
    )
    completion_date_struct: PartialDateStruct | None = Field(
        default=None, alias="completionDateStruct"
    )
    study_first_submit_date: SafeStr | None = Field(
        default=None, alias="studyFirstSubmitDate"
    )
    study_first_submit_qc_date: SafeStr | None = Field(
        default=None, alias="studyFirstSubmitQcDate"
    )
    study_first_post_date_struct: DateStruct | None = Field(
        default=None, alias="studyFirstPostDateStruct"
    )
    results_waived: bool | None = Field(default=None, alias="resultsWaived")
    results_first_submit_date: SafeStr | None = Field(
        default=None, alias="resultsFirstSubmitDate"
    )
    results_first_submit_qc_date: SafeStr | None = Field(
        default=None, alias="resultsFirstSubmitQcDate"
    )
    results_first_post_date_struct: DateStruct | None = Field(
        default=None, alias="resultsFirstPostDateStruct"
    )
    disp_first_submit_date: SafeStr | None = Field(
        default=None, alias="dispFirstSubmitDate"
    )
    disp_first_submit_qc_date: SafeStr | None = Field(
        default=None, alias="dispFirstSubmitQcDate"
    )
    disp_first_post_date_struct: DateStruct | None = Field(
        default=None, alias="dispFirstPostDateStruct"
    )
    last_update_submit_date: SafeStr | None = Field(
        default=None, alias="lastUpdateSubmitDate"
    )
    last_update_post_date_struct: DateStruct | None = Field(
        default=None, alias="lastUpdatePostDateStruct"
    )


class ProtocolSection(BaseModel):
    """The protocol section of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    identification_module: IdentificationModule | None = Field(
        default=None, alias="identificationModule"
    )
    status_module: StatusModule | None = Field(default=None, alias="statusModule")
    sponsor_collaborators_module: SponsorCollaboratorsModule | None = Field(
        default=None, alias="sponsorCollaboratorsModule"
    )
    oversight_module: OversightModule | None = Field(
        default=None, alias="oversightModule"
    )
    description_module: DescriptionModule | None = Field(
        default=None, alias="descriptionModule"
    )
    conditions_module: ConditionsModule | None = Field(
        default=None, alias="conditionsModule"
    )
    design_module: DesignModule | None = Field(default=None, alias="designModule")
    arms_interventions_module: ArmsInterventionsModule | None = Field(
        default=None, alias="armsInterventionsModule"
    )
    outcomes_module: OutcomesModule | None = Field(default=None, alias="outcomesModule")
    eligibility_module: EligibilityModule | None = Field(
        default=None, alias="eligibilityModule"
    )
    contacts_locations_module: ContactsLocationsModule | None = Field(
        default=None, alias="contactsLocationsModule"
    )
    references_module: ReferencesModule | None = Field(
        default=None, alias="referencesModule"
    )
    ipd_sharing_statement_module: IpdSharingStatementModule | None = Field(
        default=None, alias="ipdSharingStatementModule"
    )


class ResultsSection(BaseModel):
    """The results section of a study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    participant_flow_module: ParticipantFlowModule | None = Field(
        default=None, alias="participantFlowModule"
    )
    baseline_characteristics_module: BaselineCharacteristicsModule | None = Field(
        default=None, alias="baselineCharacteristicsModule"
    )
    outcome_measures_module: OutcomeMeasuresModule | None = Field(
        default=None, alias="outcomeMeasuresModule"
    )
    adverse_events_module: AdverseEventsModule | None = Field(
        default=None, alias="adverseEventsModule"
    )
    more_info_module: MoreInfoModule | None = Field(
        default=None, alias="moreInfoModule"
    )


class Study(BaseModel):
    """A ClinicalTrials.gov study record."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    protocol_section: ProtocolSection | None = Field(
        default=None, alias="protocolSection"
    )
    results_section: ResultsSection | None = Field(default=None, alias="resultsSection")
    annotation_section: AnnotationSection | None = Field(
        default=None, alias="annotationSection"
    )
    document_section: DocumentSection | None = Field(
        default=None, alias="documentSection"
    )
    derived_section: DerivedSection | None = Field(default=None, alias="derivedSection")
    has_results: bool | None = Field(default=None, alias="hasResults")

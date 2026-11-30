"""Pydantic models for the project, person, organisation, and fund records."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList

from .common import GtrRecord, IdentifierList, Money, TopicCategory


class HealthCategoryList(BaseModel):
    """The health category list of a project (``healthCategories``)."""

    model_config = ConfigDict(extra="allow")

    health_category: SafeList[TopicCategory] = Field(
        default_factory=list, alias="healthCategory"
    )


class ResearchSubjectList(BaseModel):
    """The research subject list of a project (``researchSubjects``)."""

    model_config = ConfigDict(extra="allow")

    research_subject: SafeList[TopicCategory] = Field(
        default_factory=list, alias="researchSubject"
    )


class ResearchTopicList(BaseModel):
    """The research topic list of a project (``researchTopics``)."""

    model_config = ConfigDict(extra="allow")

    research_topic: SafeList[TopicCategory] = Field(
        default_factory=list, alias="researchTopic"
    )


class ResearchActivityList(BaseModel):
    """The research activity list of a project (``researchActivities``)."""

    model_config = ConfigDict(extra="allow")

    research_activity: SafeList[TopicCategory] = Field(
        default_factory=list, alias="researchActivity"
    )


class RcukProgrammeList(BaseModel):
    """The RCUK programme list of a project (``rcukProgrammes``)."""

    model_config = ConfigDict(extra="allow")

    rcuk_programme: SafeList[TopicCategory] = Field(
        default_factory=list, alias="rcukProgramme"
    )


class Project(GtrRecord):
    """One funded project of the Gateway to Research.

    ``start`` and ``end`` are epoch milliseconds; the funded dates usually
    live on the linked fund records instead. Unknown fields are kept.
    """

    model_config = ConfigDict(extra="allow")

    title: str | None = None
    status: str | None = None
    grant_category: str | None = Field(None, alias="grantCategory")
    lead_funder: str | None = Field(None, alias="leadFunder")
    lead_organisation_department: str | None = Field(
        None, alias="leadOrganisationDepartment"
    )
    abstract_text: str | None = Field(None, alias="abstractText")
    tech_abstract_text: str | None = Field(None, alias="techAbstractText")
    potential_impact: str | None = Field(None, alias="potentialImpact")
    start: int | None = None
    end: int | None = None
    identifiers: IdentifierList | None = None
    health_categories: HealthCategoryList | None = Field(None, alias="healthCategories")
    research_subjects: ResearchSubjectList | None = Field(
        None, alias="researchSubjects"
    )
    research_topics: ResearchTopicList | None = Field(None, alias="researchTopics")
    research_activities: ResearchActivityList | None = Field(
        None, alias="researchActivities"
    )
    rcuk_programmes: RcukProgrammeList | None = Field(None, alias="rcukProgrammes")
    participant_values: Any = Field(None, alias="participantValues")


class Person(GtrRecord):
    """One person of the Gateway to Research."""

    model_config = ConfigDict(extra="allow")

    first_name: str | None = Field(None, alias="firstName")
    other_names: str | None = Field(None, alias="otherNames")
    surname: str | None = None
    email: str | None = None
    orcid_id: str | None = Field(None, alias="orcidId")


class Address(BaseModel):
    """One address of an organisation. Unknown fields are kept."""

    model_config = ConfigDict(extra="allow")

    address_type: str | None = Field(None, alias="type")
    line1: str | None = None
    line2: str | None = None
    line3: str | None = None
    line4: str | None = None
    line5: str | None = None
    city: str | None = None
    county: str | None = None
    post_code: str | None = Field(None, alias="postCode")
    region: str | None = None
    country: str | None = None


class AddressList(BaseModel):
    """The address list of an organisation (``addresses``)."""

    model_config = ConfigDict(extra="allow")

    address: SafeList[Address] = Field(default_factory=list)


class Organisation(GtrRecord):
    """One organisation of the Gateway to Research."""

    model_config = ConfigDict(extra="allow")

    name: str | None = None
    reg_number: str | None = Field(None, alias="regNumber")
    website: str | None = None
    addresses: AddressList | None = None


class Fund(GtrRecord):
    """One fund record; the funded value and dates of a project.

    ``start`` and ``end`` are epoch milliseconds.
    """

    model_config = ConfigDict(extra="allow")

    start: int | None = None
    end: int | None = None
    value_pounds: Money | None = Field(None, alias="valuePounds")
    category: str | None = None
    type: str | None = None


__all__ = [
    "Address",
    "AddressList",
    "Fund",
    "Organisation",
    "Person",
    "Project",
]

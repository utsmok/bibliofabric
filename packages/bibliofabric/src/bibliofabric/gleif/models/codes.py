"""Models for the code lists, issuers, completions, and field metadata.

These resources answer small attribute sets; every model keeps extra
attributes so code lists can grow without breaking the client.
"""

from datetime import date, datetime

from pydantic import ConfigDict, Field

from .common import GleifApiResource, GleifModel

_Config = ConfigDict(extra="allow", populate_by_name=True)


class LocalizedText(GleifModel):
    """One name of a code-list entry with its language."""

    model_config = _Config

    name: str | None = None
    local_name: str | None = Field(None, alias="localName")
    language: str | None = None
    language_code: str | None = Field(None, alias="languageCode")
    transliterated_name: str | None = Field(None, alias="transliteratedName")


class LeiIssuer(GleifApiResource):
    """An LEI issuing organization (JSON:API type ``lei-issuers``)."""

    lei: str | None = None
    name: str | None = None
    marketing_name: str | None = Field(None, alias="marketingName")
    website: str | None = None
    accreditation_date: datetime | None = Field(None, alias="accreditationDate")


class LeiIssuerJurisdiction(GleifApiResource):
    """One jurisdiction an LEI issuer is accredited for."""

    country_code: str | None = Field(None, alias="countryCode")
    accredited_as: str | None = Field(None, alias="accreditedAs")
    start_date: datetime | None = Field(None, alias="startDate")
    end_date: datetime | None = Field(None, alias="endDate")
    is_accredited_for_funds: bool | None = Field(None, alias="isAccreditedForFunds")


class VleiIssuer(GleifApiResource):
    """A verifier of LEIs, or vLEI issuer (JSON:API type ``vlei-issuers``)."""

    lei: str | None = None
    name: str | None = None
    marketing_name: str | None = Field(None, alias="marketingName")
    website: str | None = None
    qualification_date: datetime | None = Field(None, alias="qualificationDate")


class Country(GleifApiResource):
    """One ISO 3166 country (JSON:API type ``countries``)."""

    code: str | None = None
    name: str | None = None


class Region(GleifApiResource):
    """One ISO 3166 subdivision (JSON:API type ``regions``)."""

    code: str | None = None
    name: str | None = None
    names: list[LocalizedText] | None = None


class Jurisdiction(GleifApiResource):
    """One GLEIF-accepted legal jurisdiction (JSON:API type ``jurisdictions``)."""

    code: str | None = None
    name: str | None = None


class EntityLegalForm(GleifApiResource):
    """One EFLF legal form code (JSON:API type ``entity-legal-forms``)."""

    code: str | None = None
    country: str | None = None
    jurisdiction: str | None = None
    country_code: str | None = Field(None, alias="countryCode")
    subdivision_code: str | None = Field(None, alias="subdivisionCode")
    date_created: date | None = Field(None, alias="dateCreated")
    status: str | None = None
    names: list[LocalizedText] | None = None


class OfficialOrganizationalRole(GleifApiResource):
    """One official organizational role code (JSON:API type ``official-organizational-roles``)."""

    code: str | None = None
    country: str | None = None
    jurisdiction: str | None = None
    country_code: str | None = Field(None, alias="countryCode")
    subdivision_code: str | None = Field(None, alias="subdivisionCode")
    date_created: date | None = Field(None, alias="dateCreated")
    status: str | None = None
    elf_code: str | None = Field(None, alias="elfCode")
    names: list[LocalizedText] | None = None


class RegistrationAuthorityJurisdiction(GleifModel):
    """One jurisdiction a registration authority covers."""

    model_config = _Config

    country: str | None = None
    country_code: str | None = Field(None, alias="countryCode")
    jurisdiction: str | None = None


class RegistrationAuthority(GleifApiResource):
    """One GLEIF registration authority code (JSON:API type ``registration-authorities``)."""

    code: str | None = None
    international_name: str | None = Field(None, alias="internationalName")
    local_name: str | None = Field(None, alias="localName")
    international_organization_name: str | None = Field(
        None, alias="internationalOrganizationName"
    )
    local_organization_name: str | None = Field(None, alias="localOrganizationName")
    website: str | None = None
    jurisdictions: list[RegistrationAuthorityJurisdiction] | None = None


class RegistrationAgent(GleifApiResource):
    """One registration agent (JSON:API type ``registration-agents``)."""

    name: str | None = None
    lei: str | None = None
    lei_issuer: str | None = Field(None, alias="leiIssuer")
    websites: list[str] | None = None


class DataField(GleifApiResource):
    """One LEI data field of the ``fields`` endpoint.

    ``field`` is the key a filter or sort accepts (``entity.legalName``),
    ``data_type`` is ``STRING``, ``ENUM``, ``DATE``, or ``RESOURCE``.
    """

    field: str | None = None
    label: str | None = None
    data_type: str | None = Field(None, alias="data_type")
    enum: dict[str, str] | list[str] | None = None
    resource: str | None = None
    sortable: bool | None = None
    operators: list[str] | None = None
    contexts: list[str] | None = None
    json_path: str | None = Field(None, alias="jsonPath")
    xpath: str | None = None


class Autocompletion(GleifApiResource):
    """One autocompletion suggestion (JSON:API type ``autocompletions``)."""

    value: str | None = None
    highlighting: str | None = None


class FuzzyCompletion(GleifApiResource):
    """One fuzzy match suggestion (JSON:API type ``fuzzycompletions``)."""

    value: str | None = None


__all__ = [
    "Autocompletion",
    "Country",
    "DataField",
    "EntityLegalForm",
    "FuzzyCompletion",
    "Jurisdiction",
    "LeiIssuer",
    "LeiIssuerJurisdiction",
    "LocalizedText",
    "OfficialOrganizationalRole",
    "Region",
    "RegistrationAgent",
    "RegistrationAuthority",
    "RegistrationAuthorityJurisdiction",
    "VleiIssuer",
]

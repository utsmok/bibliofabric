"""Pydantic models for the HAL referential records.

Every ``/ref/<name>`` route answers the same Solr shape as ``/search/``;
only the field names differ per referential. ``ref/instance`` carries its
own small schema (``id``, ``code``, ``name``, ``url``, ``deprecated``).
"""

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeInt, SafeList, SafeStr


class HalStructure(BaseModel):
    """One research structure of ``/ref/structure``."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    docid: SafeStr = Field("", alias="docid")
    label: SafeStr = Field("", alias="label_s")
    name: SafeStr = Field("", alias="name_s")
    acronym: SafeStr = Field("", alias="acronym_s")
    type: SafeStr = Field("", alias="type_s")
    """``laboratory``, ``institution``, ``regroupinstitution``, ..."""
    country: SafeStr = Field("", alias="country_s")
    address: SafeList[str] = Field(default_factory=list, alias="address_s")
    valid: SafeStr = Field("", alias="valid_s")
    """``VALID``, ``OLD``, or ``INCOMING``."""
    locked: bool | None = Field(None, alias="locked_bool")
    parent_docid: SafeList[int] = Field(default_factory=list, alias="parentDocid_i")
    parent_name: SafeList[str] = Field(default_factory=list, alias="parentName_s")
    parent_acronym: SafeList[str] = Field(default_factory=list, alias="parentAcronym_s")
    parent_type: SafeList[str] = Field(default_factory=list, alias="parentType_s")
    parent_ror: SafeList[str] = Field(default_factory=list, alias="parentRor_s")
    parent_idref: SafeList[str] = Field(default_factory=list, alias="parentIdref_s")
    parent_isni: SafeList[str] = Field(default_factory=list, alias="parentIsni_s")
    parent_url: SafeList[str] = Field(default_factory=list, alias="parentUrl_s")
    parent_country: SafeList[str] = Field(default_factory=list, alias="parentCountry_s")
    parent_address: SafeList[str] = Field(default_factory=list, alias="parentAddress_s")
    update_date: SafeStr = Field("", alias="updateDate_s")


class HalJournal(BaseModel):
    """One journal of ``/ref/journal``."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    docid: SafeStr = Field("", alias="docid")
    title: SafeStr = Field("", alias="title_s")
    label: SafeStr = Field("", alias="label_s")
    issn: SafeList[str] = Field(default_factory=list, alias="issn_s")
    eissn: SafeList[str] = Field(default_factory=list, alias="eissn_s")
    publisher: SafeStr = Field("", alias="publisher_s")
    url: SafeStr = Field("", alias="url_s")
    doi_root: SafeStr = Field("", alias="doiRoot_s")
    valid: SafeStr = Field("", alias="valid_s")
    """``VALID``, ``OLD``, or ``INCOMING``."""
    alias_docids: SafeList[int] = Field(default_factory=list, alias="aliasDocid_i")
    update_date: SafeStr = Field("", alias="updateDate_s")


class HalAuthor(BaseModel):
    """One author reference of ``/ref/author``.

    A ``docid`` has the form ``<form>-<person>`` (for example
    ``164005-0``); ``form_i`` is the numeric form part.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    docid: SafeStr = Field("", alias="docid")
    form: SafeInt = Field(0, alias="form_i")
    first_name: SafeStr = Field("", alias="firstName_s")
    last_name: SafeStr = Field("", alias="lastName_s")
    full_name: SafeStr = Field("", alias="fullName_s")
    full_name_sci: SafeStr = Field("", alias="fullName_sci")
    valid: SafeStr = Field("", alias="valid_s")
    """``VALID``, ``OLD``, or ``INCOMING``."""


class HalDomain(BaseModel):
    """One HAL domain of ``/ref/domain``."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    docid: SafeStr = Field("", alias="docid")
    code: SafeStr = Field("", alias="code_s")
    """Domain code, for example ``chim`` or ``info.info-io``."""
    label: SafeStr = Field("", alias="label_s")
    label_en: SafeStr = Field("", alias="en_domain_s")
    label_fr: SafeStr = Field("", alias="fr_domain_s")
    level: SafeInt = Field(0, alias="level_i")
    parent_docid: SafeInt = Field(0, alias="parent_i")
    have_next: bool | None = Field(None, alias="haveNext_bool")


class HalInstance(BaseModel):
    """One portal instance of ``/ref/instance``."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: SafeStr = Field("", alias="id")
    code: SafeStr = Field("", alias="code")
    """Portal code used in ``/search/<code>/`` paths, for example ``tel``."""
    name: SafeStr = Field("", alias="name")
    url: SafeStr = Field("", alias="url")
    deprecated: bool | None = Field(None, alias="deprecated")


class HalProject(BaseModel):
    """One funding project of ``/ref/anrproject`` or ``/ref/europeanproject``."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    docid: SafeStr = Field("", alias="docid")
    title: SafeStr = Field("", alias="title_s")
    acronym: SafeStr = Field("", alias="acronym_s")
    reference: SafeStr = Field("", alias="reference_s")
    """Grant reference, for example ``ANR-06-BLAN-0273``."""
    openaire_id: SafeStr = Field("", alias="openaireId_s")
    year: SafeStr = Field("", alias="yearDate_s")
    valid: SafeStr = Field("", alias="valid_s")
    """``VALID``, ``OLD``, or ``INCOMING``."""


class HalMetadata(BaseModel):
    """One metadata value of ``/ref/metadatalist``."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    docid: SafeStr = Field("", alias="docid")
    meta_name: SafeStr = Field("", alias="metaName_s")
    """Metadata field name, for example ``dumas_degreeSubject``."""
    meta_value: SafeStr = Field("", alias="metaValue_s")
    """Numeric code of the value."""
    label: SafeStr = Field("", alias="label_s")
    meta_label: SafeList[str] = Field(default_factory=list, alias="metaLabel_s")
    label_en: SafeStr = Field("", alias="en_metaLabel_s")
    label_fr: SafeStr = Field("", alias="fr_metaLabel_s")


class Doctype(BaseModel):
    """One document type of ``/ref/doctype``.

    ``children`` holds the subtypes (for example ``ARTREV`` under ``ART``).
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    code: SafeStr = ""
    label: SafeStr = ""
    children: list["Doctype"] = Field(default_factory=list)


__all__ = [
    "Doctype",
    "HalAuthor",
    "HalDomain",
    "HalInstance",
    "HalJournal",
    "HalMetadata",
    "HalProject",
    "HalStructure",
]

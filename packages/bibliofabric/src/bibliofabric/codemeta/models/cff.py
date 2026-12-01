"""Pydantic models for CITATION.cff files (Citation File Format 1.2.0).

Field names and types follow the published 1.2.0 JSON Schema. Top-level
records and reference objects use ``extra="forbid"`` because the schema sets
``additionalProperties: false``; a file with a key the format does not
define is rejected instead of parsed.
"""

import re
from datetime import date
from typing import Annotated, Any, Literal

from pydantic import (
    AliasGenerator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    field_validator,
)
from pydantic.alias_generators import to_snake

from bibliofabric import SafeList

#: Highest value the schema accepts for a reference ``month``.
MAX_MONTH = 12

ORCID_PATTERN = r"^https://orcid\.org/[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]$"
CFF_VERSION_PATTERN = r"^\d+\.\d+\.\d+$"


def _scalar_str(value: Any) -> Any:
    """Turn YAML number literals such as ``version: 1.0`` into strings."""
    if isinstance(value, int | float) and not isinstance(value, bool):
        return str(value)
    return value


WireStr = Annotated[str, BeforeValidator(_scalar_str)]
"""String field that accepts the numbers YAML makes of unquoted ``1.0``
style scalars."""


def _kebab(name: str) -> str:
    """Map the snake_case field name to the kebab-case wire name."""
    return to_snake(name).replace("_", "-")


_KEBAB_ALIAS = AliasGenerator(validation_alias=_kebab)


class CffPerson(BaseModel):
    """A person in CFF form: ``given-names``/``family-names`` and contact keys."""

    model_config = ConfigDict(
        extra="forbid", populate_by_name=True, alias_generator=_KEBAB_ALIAS
    )

    given_names: WireStr | None = None
    family_names: WireStr | None = None
    name_particle: WireStr | None = None
    name_prefix: WireStr | None = None
    name_suffix: WireStr | None = None
    alias: WireStr | None = None
    affiliation: WireStr | None = None
    address: WireStr | None = None
    city: WireStr | None = None
    country: WireStr | None = None
    region: WireStr | None = None
    post_code: WireStr | None = None
    email: WireStr | None = None
    fax: WireStr | None = None
    tel: WireStr | None = None
    orcid: WireStr | None = None
    website: WireStr | None = None

    @field_validator("orcid")
    @classmethod
    def _check_orcid(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not re.match(ORCID_PATTERN, value):
            raise ValueError(
                f"orcid must match {ORCID_PATTERN}, got {value!r}; older CFF "
                "1.0 files use http:// URLs or bare ids, which the format rejects"
            )
        return value


class CffEntity(BaseModel):
    """An organization author or contact in CFF form, keyed by ``name``."""

    model_config = ConfigDict(
        extra="forbid", populate_by_name=True, alias_generator=_KEBAB_ALIAS
    )

    name: WireStr
    alias: WireStr | None = None
    address: WireStr | None = None
    city: WireStr | None = None
    country: WireStr | None = None
    region: WireStr | None = None
    post_code: WireStr | None = None
    email: WireStr | None = None
    fax: WireStr | None = None
    tel: WireStr | None = None
    orcid: WireStr | None = None
    website: WireStr | None = None
    date_start: date | None = None
    date_end: date | None = None
    location: WireStr | None = None

    @field_validator("orcid")
    @classmethod
    def _check_orcid(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not re.match(ORCID_PATTERN, value):
            raise ValueError(
                f"orcid must match {ORCID_PATTERN}, got {value!r}; older CFF "
                "1.0 files use http:// URLs or bare ids, which the format rejects"
            )
        return value


#: One author or contact entry; a mapping fits whichever side carries its keys.
CffActor = CffPerson | CffEntity


class CffIdentifier(BaseModel):
    """One identifier of a work: ``doi``, ``url``, or ``swh``."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    type: Literal["doi", "url", "swh"]
    value: str
    description: str | None = None


class CffReference(BaseModel):
    """One entry of ``references`` or ``preferred-citation``.

    The entity fields accept the plain strings older CFF 1.0 files write
    where the 1.2.0 schema wants an entity object.
    """

    model_config = ConfigDict(
        extra="forbid", populate_by_name=True, alias_generator=_KEBAB_ALIAS
    )

    type: Literal[
        "art",
        "article",
        "audiovisual",
        "bill",
        "blog",
        "book",
        "catalogue",
        "conference-paper",
        "conference",
        "data",
        "database",
        "dictionary",
        "edited-work",
        "encyclopedia",
        "film-broadcast",
        "generic",
        "government-document",
        "grant",
        "hearing",
        "historical-work",
        "legal-case",
        "legal-rule",
        "magazine-article",
        "manual",
        "map",
        "multimedia",
        "music",
        "newspaper-article",
        "pamphlet",
        "patent",
        "personal-communication",
        "proceedings",
        "report",
        "serial",
        "slides",
        "software-code",
        "software-container",
        "software-executable",
        "software-virtual-machine",
        "software",
        "sound-recording",
        "standard",
        "statute",
        "thesis",
        "unpublished",
        "video",
        "website",
    ]
    title: WireStr
    authors: SafeList[CffActor]
    abbreviation: WireStr | None = None
    abstract: WireStr | None = None
    collection_doi: WireStr | None = None
    collection_title: WireStr | None = None
    collection_type: WireStr | None = None
    commit: WireStr | None = None
    conference: CffEntity | str | None = None
    contact: SafeList[CffActor] | None = None
    copyright: WireStr | None = None
    data_type: WireStr | None = None
    database: WireStr | None = None
    database_provider: CffEntity | str | None = None
    date_accessed: date | None = None
    date_downloaded: date | None = None
    date_published: date | None = None
    date_released: date | None = None
    department: WireStr | None = None
    doi: WireStr | None = None
    edition: WireStr | None = None
    editors: SafeList[CffActor] | None = None
    editors_series: SafeList[CffActor] | None = None
    end: int | str | None = None
    entry: WireStr | None = None
    filename: WireStr | None = None
    format: WireStr | None = None
    identifiers: SafeList[CffIdentifier] | None = None
    institution: CffEntity | str | None = None
    isbn: WireStr | None = None
    issn: WireStr | None = None
    issue: int | str | None = None
    issue_date: WireStr | None = None
    issue_title: WireStr | None = None
    journal: WireStr | None = None
    keywords: SafeList[str] | None = None
    languages: SafeList[str] | None = None
    license: SafeList[str] | None = None
    license_url: WireStr | None = None
    loc_end: int | str | None = None
    loc_start: int | str | None = None
    location: CffEntity | str | None = None
    medium: WireStr | None = None
    month: int | str | None = None
    nihmsid: WireStr | None = None
    notes: WireStr | None = None
    number: int | str | None = None
    number_volumes: int | str | None = None
    pages: int | str | None = None
    patent_states: SafeList[str] | None = None
    pmcid: WireStr | None = None
    publisher: CffEntity | str | None = None
    recipients: SafeList[CffActor] | None = None
    repository: WireStr | None = None
    repository_artifact: WireStr | None = None
    repository_code: WireStr | None = None
    scope: WireStr | None = None
    section: int | str | None = None
    senders: SafeList[CffActor] | None = None
    start: int | str | None = None
    status: WireStr | None = None
    term: WireStr | None = None
    thesis_type: WireStr | None = None
    translators: SafeList[CffActor] | None = None
    url: WireStr | None = None
    version: WireStr | None = None
    volume: int | str | None = None
    volume_title: WireStr | None = None
    year: int | str | None = None
    year_original: int | str | None = None

    @field_validator("month", mode="before")
    @classmethod
    def _reject_bool_month(cls, value: Any) -> Any:
        if isinstance(value, bool):
            raise ValueError(f"month must be 1 to {MAX_MONTH}, not a boolean")
        return value

    @field_validator("month")
    @classmethod
    def _check_month(cls, value: int | str | None) -> int | str | None:
        if value is None:
            return None
        if isinstance(value, bool):
            raise ValueError(f"month must be 1 to {MAX_MONTH}, not a boolean")
        if isinstance(value, int) and not 1 <= value <= MAX_MONTH:
            raise ValueError(f"month must be 1 to {MAX_MONTH}, got {value}")
        if isinstance(value, str) and value not in tuple(
            str(m) for m in range(1, MAX_MONTH + 1)
        ):
            raise ValueError(
                f"month must be the string form of 1 to {MAX_MONTH}, got {value!r}"
            )
        return value


class CffRecord(BaseModel):
    """A parsed CITATION.cff document.

    The field list and the required keys follow the 1.2.0 schema
    (``cff-version``, ``title``, ``message``, ``authors``); unknown keys are
    rejected, so a file with top-level keys the format does not define, such
    as a stray ``journal``, fails with the offending key in the message.
    """

    model_config = ConfigDict(
        extra="forbid", populate_by_name=True, alias_generator=_KEBAB_ALIAS
    )

    cff_version: WireStr
    message: WireStr
    title: WireStr
    authors: SafeList[CffActor]
    work_type: Literal["software", "dataset"] | None = Field(
        default=None, validation_alias="type"
    )
    abstract: WireStr | None = None
    commit: WireStr | None = None
    contact: SafeList[CffActor] | None = None
    date_released: date | None = None
    doi: WireStr | None = None
    identifiers: SafeList[CffIdentifier] | None = None
    keywords: SafeList[str] | None = None
    license: SafeList[str] | None = None
    license_url: WireStr | None = None
    preferred_citation: CffReference | None = None
    references: SafeList[CffReference] | None = None
    repository: WireStr | None = None
    repository_artifact: WireStr | None = None
    repository_code: WireStr | None = None
    url: WireStr | None = None
    version: WireStr | None = None

    @field_validator("cff_version")
    @classmethod
    def _check_cff_version(cls, value: str) -> str:
        if not re.match(CFF_VERSION_PATTERN, value):
            raise ValueError(f"cff-version must look like 1.2.0, got {value!r}")
        return value


__all__ = [
    "CFF_VERSION_PATTERN",
    "ORCID_PATTERN",
    "CffActor",
    "CffEntity",
    "CffIdentifier",
    "CffPerson",
    "CffRecord",
    "CffReference",
]

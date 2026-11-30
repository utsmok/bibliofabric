"""Models for LEI records, relationship records, and related Level 2 data.

Field names follow the GLEIF JSON:API attribute names in snake_case, with
the camelCase wire name as a pydantic alias. Every model keeps extra
attributes, so fields the CDF schema adds stay reachable.
"""

from datetime import datetime
from typing import Any

from pydantic import ConfigDict, Field

from .common import GleifApiResource, GleifModel, JsonApiIdentifier

_Config = ConfigDict(extra="allow", populate_by_name=True)


class Name(GleifModel):
    """A legal, transliterated, or previous name of an entity."""

    model_config = _Config

    name: str | None = None
    language: str | None = None
    type: str | None = None


class Address(GleifModel):
    """One postal address of an entity."""

    model_config = _Config

    language: str | None = None
    address_lines: list[str] | None = Field(None, alias="addressLines")
    address_number: str | None = Field(None, alias="addressNumber")
    address_number_within_building: str | None = Field(
        None, alias="addressNumberWithinBuilding"
    )
    mail_routing: str | None = Field(None, alias="mailRouting")
    city: str | None = None
    region: str | None = None
    country: str | None = None
    postal_code: str | None = Field(None, alias="postalCode")


class LegalForm(GleifModel):
    """The legal form code of an entity, or a free-text ``other`` value."""

    model_config = _Config

    id: str | None = None
    other: str | None = None


class Expiration(GleifModel):
    """Why and when an entity ceased to exist."""

    model_config = _Config

    date: str | None = None
    reason: str | None = None


class IdAndOther(GleifModel):
    """A reference with an official code (``id``) and an ``other`` fallback."""

    model_config = _Config

    id: str | None = None
    other: str | None = None


class Registration(GleifModel):
    """The registration block of an LEI or relationship record."""

    model_config = _Config

    status: str | None = None
    initial_registration_date: datetime | None = Field(
        None, alias="initialRegistrationDate"
    )
    last_update_date: datetime | None = Field(None, alias="lastUpdateDate")
    next_renewal_date: datetime | None = Field(None, alias="nextRenewalDate")
    managing_lou: str | None = Field(None, alias="managingLou")
    corroboration_level: str | None = Field(None, alias="corroborationLevel")
    corroboration_documents: str | None = Field(None, alias="corroborationDocuments")
    corroboration_reference: str | None = Field(None, alias="corroborationReference")
    validated_at: IdAndOther | None = Field(None, alias="validatedAt")
    validated_as: str | None = Field(None, alias="validatedAs")
    other_validation_authorities: list[Any] | None = Field(
        None, alias="otherValidationAuthorities"
    )


class Entity(GleifModel):
    """The legal entity data of an LEI record (CDF Level 1)."""

    model_config = _Config

    legal_name: Name | None = Field(None, alias="legalName")
    other_names: list[Name] | None = Field(None, alias="otherNames")
    transliterated_other_names: list[Name] | None = Field(
        None, alias="transliteratedOtherNames"
    )
    legal_address: Address | None = Field(None, alias="legalAddress")
    headquarters_address: Address | None = Field(None, alias="headquartersAddress")
    other_addresses: list[Address] | None = Field(None, alias="otherAddresses")
    registered_at: IdAndOther | None = Field(None, alias="registeredAt")
    registered_as: str | None = Field(None, alias="registeredAs")
    jurisdiction: str | None = None
    category: str | None = None
    sub_category: str | None = Field(None, alias="subCategory")
    legal_form: LegalForm | None = Field(None, alias="legalForm")
    status: str | None = None
    creation_date: str | None = Field(None, alias="creationDate")
    expiration: Expiration | None = None
    successor_entity: Name | None = Field(None, alias="successorEntity")
    successor_entities: list[Name] | None = Field(None, alias="successorEntities")
    associated_entity: Name | None = Field(None, alias="associatedEntity")
    event_groups: list[Any] | None = Field(None, alias="eventGroups")


class LeiRecord(GleifApiResource):
    """One LEI record (JSON:API type ``lei-records``).

    Convenience properties read the two most used values out of the nested
    blocks: :attr:`legal_name` and :attr:`country`.
    """

    lei: str | None = None
    name: str | None = None
    status: str | None = None
    # The mapped-identifier attributes are a string for most records and a
    # list of strings for some (spglobal observed as a list live).
    bic: str | list[str] | None = None
    mic: str | list[str] | None = None
    ocid: str | list[str] | None = None
    qcc: str | list[str] | None = None
    spglobal: str | list[str] | None = None
    conformity_flag: str | None = Field(None, alias="conformityFlag")
    gem: str | None = None
    entity: Entity | None = None
    registration: Registration | None = None

    @property
    def legal_name(self) -> str | None:
        """The official legal name of the entity."""
        if self.entity is None or self.entity.legal_name is None:
            return None
        return self.entity.legal_name.name

    @property
    def country(self) -> str | None:
        """The ISO 3166 country of the legal address."""
        if self.entity is None or self.entity.legal_address is None:
            return None
        return self.entity.legal_address.country


class RelationshipPeriod(GleifModel):
    """One accounting or relationship period of a relationship."""

    model_config = _Config

    start_date: datetime | None = Field(None, alias="startDate")
    end_date: datetime | None = Field(None, alias="endDate")
    type: str | None = None


class RelationshipDetail(GleifModel):
    """The relationship edge between a start node and an end node."""

    model_config = _Config

    start_node: JsonApiIdentifier | None = Field(None, alias="startNode")
    end_node: JsonApiIdentifier | None = Field(None, alias="endNode")
    type: str | None = None
    status: str | None = None
    periods: list[RelationshipPeriod] | None = None


class RelationshipRecord(GleifApiResource):
    """One Level 2 relationship record (JSON:API type ``relationship-records``).

    The ``id`` concatenates the child LEI, the relationship type, and a
    hash of the reporting data.
    """

    valid_from: datetime | None = Field(None, alias="validFrom")
    valid_to: datetime | None = Field(None, alias="validTo")
    relationship: RelationshipDetail | None = None
    registration: Registration | None = None
    extension: dict[str, Any] | None = None


class ReportingException(GleifApiResource):
    """A Level 2 reporting exception (JSON:API type ``reporting-exceptions``).

    The direct and ultimate parent routes answer 404 when no exception is
    filed, so the client surfaces them as ``None``. Attribute fields beyond
    ``id`` and ``type`` stay in ``model_extra`` until a real payload
    confirms their names.
    """


class Isin(GleifApiResource):
    """One ISIN-to-LEI mapping (JSON:API type ``isins``)."""

    lei: str | None = None
    isin: str | None = None


class FieldModification(GleifApiResource):
    """One change to an LEI record field (JSON:API type ``field-modifications``)."""

    lei: str | None = None
    record_type: str | None = Field(None, alias="recordType")
    modification_type: str | None = Field(None, alias="modificationType")
    field: str | None = None
    date: datetime | None = None
    value_old: str | None = Field(None, alias="valueOld")
    value_new: str | None = Field(None, alias="valueNew")
    context: dict[str, Any] | str | None = None


__all__ = [
    "Address",
    "Entity",
    "Expiration",
    "FieldModification",
    "IdAndOther",
    "Isin",
    "LeiRecord",
    "LegalForm",
    "Name",
    "Registration",
    "RelationshipDetail",
    "RelationshipPeriod",
    "RelationshipRecord",
    "ReportingException",
]

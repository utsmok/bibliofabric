"""Pydantic models for registry records (namespaces, resources,
institutions, locations).

Registry collection answers carry camelCase keys and no numeric ``id`` on
namespace and resource records (only institution records carry ``id``);
the nested copies inside the resolver dataset and the resolver answers do
carry ``id`` and ``countryCode``. Every model allows extra fields and
treats every field as optional, so both spellings of a record validate.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList, SafeStr


class Location(BaseModel):
    """A country of the registry, or the location nested in a record.

    The location routes carry ``countryName`` and ``created`` only; the
    nested copies inside institutions, resources, and resolver answers
    carry ``countryCode`` and ``countryName``.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    country_code: SafeStr | None = Field(default=None, alias="countryCode")
    country_name: SafeStr | None = Field(default=None, alias="countryName")
    created: datetime | None = None


class Institution(BaseModel):
    """An institution of the registry.

    The nested copies inside dataset resources and resolver answers omit
    ``created`` and ``modified`` and may carry ``"CURATOR_REVIEW"``
    placeholders in ``homeUrl`` and ``description``.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: int | None = None
    name: SafeStr | None = None
    home_url: SafeStr | None = Field(default=None, alias="homeUrl")
    description: SafeStr | None = None
    created: datetime | None = None
    modified: datetime | None = None
    ror_id: SafeStr | None = Field(default=None, alias="rorId")
    location: Location | None = None


class Deprecation(BaseModel):
    """The deprecation block shared by namespaces and resources."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    deprecated: bool | None = None
    deprecation_date: datetime | None = Field(default=None, alias="deprecationDate")
    deprecation_offline_date: datetime | None = Field(
        default=None, alias="deprecationOfflineDate"
    )
    render_deprecated_landing: bool | None = Field(
        default=None, alias="renderDeprecatedLanding"
    )
    deprecation_statement: SafeStr | None = Field(
        default=None, alias="deprecationStatement"
    )


class Namespace(Deprecation):
    """A namespace (prefix) of the registry.

    Collection records carry ``prefix``, ``mirId``, ``name``, ``pattern``,
    and ``description``; the resolver dataset copies add ``id`` and the
    nested ``resources`` list and may carry a ``successor``.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: int | None = None
    prefix: SafeStr | None = None
    mir_id: SafeStr | None = Field(default=None, alias="mirId")
    name: SafeStr | None = None
    pattern: SafeStr | None = None
    description: SafeStr | None = None
    created: datetime | None = None
    modified: datetime | None = None
    info_on_postmortem_access: SafeStr | None = Field(
        default=None, alias="infoOnPostmortemAccess"
    )
    sample_id: SafeStr | None = Field(default=None, alias="sampleId")
    namespace_embedded_in_lui: bool | None = Field(
        default=None, alias="namespaceEmbeddedInLui"
    )
    resources: SafeList["RegistryResource"] = Field(default_factory=list)


class RegistryResource(Deprecation):
    """A resource (provider) of the registry.

    ``providerCode`` is ``""`` when the resource has no provider code,
    which is the case for most official resources. Collection records
    carry no ``institution`` or ``location``; dataset and resolver copies
    nest both.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: int | None = None
    mir_id: SafeStr | None = Field(default=None, alias="mirId")
    url_pattern: SafeStr | None = Field(default=None, alias="urlPattern")
    name: SafeStr | None = None
    description: SafeStr | None = None
    official: bool | None = None
    provider_code: SafeStr | None = Field(default=None, alias="providerCode")
    sample_id: SafeStr | None = Field(default=None, alias="sampleId")
    resource_home_url: SafeStr | None = Field(default=None, alias="resourceHomeUrl")
    created: datetime | None = None
    modified: datetime | None = None
    protected_urls: bool | None = Field(default=None, alias="protectedUrls")
    render_protected_landing: bool | None = Field(
        default=None, alias="renderProtectedLanding"
    )
    auth_help_url: SafeStr | None = Field(default=None, alias="authHelpUrl")
    auth_help_description: SafeStr | None = Field(
        default=None, alias="authHelpDescription"
    )
    institution: Institution | None = None
    location: Location | None = None


Namespace.model_rebuild()


__all__ = ["Deprecation", "Institution", "Location", "Namespace", "RegistryResource"]

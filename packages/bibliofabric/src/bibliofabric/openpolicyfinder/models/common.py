"""Record pieces shared across the Open Policy Finder item types."""

from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from bibliofabric import SafeList, SafeStr

_SharedConfig = ConfigDict(extra="allow", populate_by_name=True)


def _blank_to_none(value: Any) -> Any:
    if isinstance(value, str) and not value.strip():
        return None
    return value


_OptionalDatetime = Annotated[datetime | None, BeforeValidator(_blank_to_none)]


class _Record(BaseModel):
    """Base of every record model: unknown keys stay, every field is optional."""

    model_config = _SharedConfig


class Phrase(_Record):
    """One human-readable phrase for a discrete value (``*_phrases``)."""

    language: SafeStr | None = None
    phrase: SafeStr | None = None
    value: SafeStr | None = None


class SystemMetadata(_Record):
    """The ``system_metadata`` section every record carries."""

    id: int | None = None
    publicly_visible: SafeStr | None = None
    date_created: _OptionalDatetime = None
    date_modified: _OptionalDatetime = None
    uri: SafeStr | None = None


class NameEntry(_Record):
    """One entry of a multilingual ``name`` or ``title`` array."""

    name: SafeStr | None = None
    title: SafeStr | None = None
    acronym: SafeStr | None = None
    preferred: SafeStr | None = None
    language: SafeStr | None = None
    url: SafeStr | None = None
    country: SafeStr | None = None
    notes: SafeStr | None = None


class UrlEntry(_Record):
    """One entry of a ``urls`` array."""

    url: SafeStr | None = None
    description: SafeStr | None = None
    entity_type: SafeStr | None = Field(None, alias="type")


class IdentifierEntry(_Record):
    """One entry of an ``identifiers`` array (``ror`` or ``other``)."""

    identifier: SafeStr | None = None
    entity_type: SafeStr | None = Field(None, alias="type")


class IssnEntry(_Record):
    """One entry of an ``issns`` array."""

    entity_type: SafeStr | None = Field(None, alias="type")
    issn: SafeStr | None = None


class TitleEntry(_Record):
    """One entry of a publication ``title`` array."""

    title: SafeStr | None = None
    acronym: SafeStr | None = None
    preferred: SafeStr | None = None
    language: SafeStr | None = None


class EffectiveDates(_Record):
    """The ``policy_effective_data`` section of a policy."""

    for_new_projects: datetime | None = None
    for_existing_projects: datetime | None = None
    earlier_compliance_encouraged: SafeStr | None = None


class LocationConstraint(_Record):
    """One ``where.location`` entry of an archiving policy."""

    location: SafeStr | None = None
    constraint: SafeStr | None = None


class NamedLocation(_Record):
    """One ``where.named_repositories`` entry of an archiving policy."""

    name: SafeStr | None = None
    url: SafeStr | None = None
    constraint: SafeStr | None = None


class WhereRule(_Record):
    """The ``where`` section of an archiving policy."""

    location: SafeList[LocationConstraint] = []
    named_repositories: SafeList[NamedLocation] = []
    constraint: SafeStr | None = None
    conditions: SafeList[SafeStr] = []


class PublishingWhere(_Record):
    """The ``where`` section of a publishing policy.

    Its ``location`` and ``constraint`` fields carry plain strings, unlike
    the object entries of the archiving ``where``.
    """

    location: SafeList[SafeStr] = []
    constraint: SafeList[SafeStr] = []
    conditions: SafeList[SafeStr] = []
    special_conditions: SafeList[SafeStr] = []


class WhenRule(_Record):
    """The ``when`` timing of an archiving policy."""

    when: SafeStr | None = None
    following_project_completion: dict[str, Any] | None = None


class DataArchivingPolicy(_Record):
    """The ``open_access_data_archiving_policy`` section."""

    requirement: SafeStr | None = None
    scope: SafeList[SafeStr] = []
    where: WhereRule | None = None
    what: SafeList[SafeStr] = []
    urls: SafeList[UrlEntry] = []
    when: WhenRule | None = None
    policy_effective_data: EffectiveDates | None = None


__all__ = [
    "DataArchivingPolicy",
    "EffectiveDates",
    "IdentifierEntry",
    "IssnEntry",
    "LocationConstraint",
    "NameEntry",
    "NamedLocation",
    "Phrase",
    "PublishingWhere",
    "SystemMetadata",
    "TitleEntry",
    "UrlEntry",
    "WhenRule",
    "WhereRule",
]

"""Pydantic models for INSPIRE author records.

The API hides author email addresses unless the caller authenticates; the
model therefore declares no email field, and bulk collection of author
emails is not allowed by the terms of use.
"""

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr

from .common import Id, InspireHepRecord, Ref

_Shared = ConfigDict(extra="allow", populate_by_name=True)


class AuthorName(BaseModel):
    """The name block of an author record."""

    model_config = _Shared

    value: SafeStr | None = None
    preferred_name: SafeStr | None = None
    titles: SafeList[str] = []
    numeration: SafeStr | None = None


class Position(BaseModel):
    """One employment position of an author, past or present."""

    model_config = _Shared

    institution: SafeStr | None = None
    record: Ref | None = None
    rank: SafeStr | None = None
    start_date: SafeStr | None = None
    end_date: SafeStr | None = None
    curated_relation: bool | None = None


class AuthorMetadata(BaseModel):
    """The ``metadata`` block of an author record."""

    model_config = _Shared

    control_number: int | None = None
    name: AuthorName | None = None
    ids: SafeList[Id] = []
    positions: SafeList[Position] = []
    stub: bool | None = None
    deleted: bool | None = None
    deleted_records: SafeList[Ref] = []
    legacy_version: SafeStr | None = None
    legacy_creation_date: SafeStr | None = None
    email_hidden: bool | None = None


class AuthorRecord(InspireHepRecord):
    """One INSPIRE author record."""

    model_config = _Shared

    metadata: AuthorMetadata | None = None

    @property
    def display_name(self) -> str | None:
        """The preferred name when set, else the canonical name value."""
        if self.metadata is None or self.metadata.name is None:
            return None
        return self.metadata.name.preferred_name or self.metadata.name.value


__all__ = ["AuthorMetadata", "AuthorName", "AuthorRecord", "Position"]

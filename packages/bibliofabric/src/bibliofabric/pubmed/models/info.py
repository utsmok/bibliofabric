"""Pydantic models of ``einfo.fcgi`` answers (JSON)."""

from pydantic import BaseModel, ConfigDict, field_validator


def _yn_to_bool(value: str | None) -> bool | None:
    """Convert the upstream ``Y``/``N`` flags to ``bool``."""
    if value == "Y":
        return True
    if value == "N":
        return False
    return None


class DbField(BaseModel):
    """One searchable field of a database."""

    model_config = ConfigDict(extra="allow")

    name: str | None = None
    fullname: str | None = None
    description: str | None = None
    termcount: str | None = None
    isdate: bool | None = None
    isnumerical: bool | None = None
    singletoken: bool | None = None
    hierarchy: bool | None = None
    ishidden: bool | None = None

    @field_validator(
        "isdate", "isnumerical", "singletoken", "hierarchy", "ishidden", mode="before"
    )
    @classmethod
    def _yn(cls, value: object) -> object:
        """Map the upstream ``Y``/``N`` strings to booleans."""
        return _yn_to_bool(value) if isinstance(value, str) else value


class DbLink(BaseModel):
    """One link from the database to another E-utilities database."""

    model_config = ConfigDict(extra="allow")

    name: str | None = None
    menuname: str | None = None
    description: str | None = None
    dbto: str | None = None


class DbInfo(BaseModel):
    """The metadata of one E-utilities database."""

    model_config = ConfigDict(extra="allow")

    dbname: str | None = None
    menuname: str | None = None
    description: str | None = None
    dbbuild: str | None = None
    count: str | None = None
    lastupdate: str | None = None
    fieldlist: list[DbField] | None = None
    linklist: list[DbLink] | None = None


__all__ = ["DbField", "DbInfo", "DbLink"]

"""Models for ``wbsearchentities`` results."""

from pydantic import BaseModel, ConfigDict, Field


class _SearchModel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)


class EntitySearchResult(_SearchModel):
    """One hit of a ``wbsearchentities`` response."""

    id: str
    label: str | None = None
    match: dict[str, str] | None = None
    description: str | None = None
    aliases: list[str] | None = None
    display_language: str | None = None
    concept_uri: str | None = Field(default=None, alias="concepturi")


__all__ = ["EntitySearchResult"]

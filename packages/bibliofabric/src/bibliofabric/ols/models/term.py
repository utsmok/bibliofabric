"""Pydantic models for OLS4 terms."""

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList


class OlsTerm(BaseModel):
    """One ontology term as the OLS4 search, select, and term routes serve it.

    ``description`` and ``synonyms`` are lists of strings; every other
    field the routes add (``ontology_prefix``, ``type``, annotation
    blocks, hierarchical links) stays in ``model_extra`` through
    ``extra="allow"``.
    """

    iri: str | None = None
    label: str | None = None
    ontology_name: str | None = None
    obo_id: str | None = None
    short_form: str | None = None
    description: SafeList[str] = Field(default_factory=list)
    synonyms: SafeList[str] = Field(default_factory=list)

    model_config = ConfigDict(extra="allow")


__all__ = ["OlsTerm"]

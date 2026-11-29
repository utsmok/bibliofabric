"""Pydantic models for the Europe PMC annotations API."""

from pydantic import BaseModel, ConfigDict, Field


class AnnotationTag(BaseModel):
    """One ontology tag attached to an annotation (``tags``)."""

    model_config = ConfigDict(extra="allow")

    name: str | None = None
    uri: str | None = None


class Annotation(BaseModel):
    """One annotation of an article: a text span plus its ontology tags."""

    model_config = ConfigDict(extra="allow")

    prefix: str | None = None
    exact: str | None = None
    postfix: str | None = None
    tags: list[AnnotationTag] | None = None
    id: str | None = None
    type: str | None = None
    sub_type: str | None = Field(None, alias="subType")
    section: str | None = None
    provider: str | None = None
    frequency: int | None = None


class ArticleAnnotations(BaseModel):
    """The annotations of one article (one element of the answer list)."""

    model_config = ConfigDict(extra="allow")

    source: str | None = None
    ext_id: str | None = Field(None, alias="extId")
    pmcid: str | None = None
    annotations: list[Annotation] | None = None


__all__ = [
    "Annotation",
    "AnnotationTag",
    "ArticleAnnotations",
]

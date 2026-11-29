"""Models for Graph API relation endpoints (``/research-products/links``)."""

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList, SafeStr


class Identifier(BaseModel):
    """An identifier with id, scheme, and url."""

    id: str | None = None
    id_scheme: str | None = Field(default=None, alias="idScheme")
    id_url: str | None = Field(default=None, alias="idUrl")

    model_config = ConfigDict(extra="allow")


class EntityRef(BaseModel):
    """Named entity with identifiers (authors, collected_from)."""

    name: SafeStr = ""
    identifiers: SafeList[Identifier] = Field(default_factory=list)

    model_config = ConfigDict(extra="allow")


class Node(BaseModel):
    """A node (source or target) in a relation link."""

    title: SafeStr = ""
    type: str | None = None
    instance_type: str | None = Field(default=None, alias="instanceType")
    publication_date: str | None = Field(default=None, alias="publicationDate")
    identifiers: SafeList[Identifier] = Field(default_factory=list)
    authors: SafeList[EntityRef] = Field(default_factory=list)
    collected_from: SafeList[EntityRef] = Field(
        default_factory=list, alias="collectedFrom"
    )

    model_config = ConfigDict(extra="allow")


class RelType(BaseModel):
    """Relation type information."""

    name: str | None = None
    type: str | None = None
    type_schema: str | None = Field(default=None, alias="typeSchema")

    model_config = ConfigDict(extra="allow")


class Relation(BaseModel):
    """A single relation link between two scholarly entities."""

    source: Node | None = None
    target: Node | None = None
    rel_type: RelType | None = Field(default=None, alias="relType")
    provenance: SafeList[str] = Field(default_factory=list)

    model_config = ConfigDict(extra="allow")


class RelationInfo(BaseModel):
    """One entry of ``/research-products/links/relations-info``."""

    relation: SafeStr = ""
    inverse: SafeStr = ""
    description: SafeStr = ""
    descriptionInverse: SafeStr = ""

    model_config = ConfigDict(extra="allow")

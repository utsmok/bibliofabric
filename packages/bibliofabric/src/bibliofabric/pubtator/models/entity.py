"""Pydantic models of the PubTator 3 entity and relation routes."""

from pydantic import BaseModel, ConfigDict, Field

_SharedConfig = ConfigDict(extra="allow", populate_by_name=True)


class EntityMatch(BaseModel):
    """One entity of the autocomplete answers.

    ``id`` is the ``@TYPE_name`` search key (``@GENE_BRAF``) that the search
    and relation routes take as their entity arguments; ``db`` and ``db_id``
    name the normalization database and the id in it.
    """

    model_config = _SharedConfig

    id: str | None = Field(default=None, alias="_id")
    biotype: str | None = None
    """Concept kind, for example ``gene``, ``chemical``, or ``variant``."""
    db: str | None = None
    db_id: str | None = None
    name: str | None = None
    description: str | None = None
    match: str | None = None
    """How the query matched, for example ``Matched on name <m>BRAF</m>``."""


class EntityRelation(BaseModel):
    """One typed relation between two entities of the relations route.

    ``source`` and ``target`` are ``@TYPE_name`` entity keys and
    ``publications`` counts the publications that support the relation.
    """

    model_config = _SharedConfig

    type: str | None = None
    """Relation kind, for example ``associate``, ``treat``, or ``inhibit``."""
    source: str | None = None
    target: str | None = None
    publications: int | None = None


__all__ = ["EntityMatch", "EntityRelation"]

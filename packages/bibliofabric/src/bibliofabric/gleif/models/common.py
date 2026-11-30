"""Shared model machinery for the GLEIF JSON:API resources.

Every GLEIF resource travels as a JSON:API resource object with ``id``,
``type``, ``attributes``, ``relationships``, and ``links`` keys. The models
here flatten that envelope, so each model exposes ``id``, every attribute
field, and the ``relationships`` and ``links`` objects at the top level.
All models allow extra fields, so attributes GLEIF adds stay available as
``model_extra`` after parsing.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, model_validator


class GleifModel(BaseModel):
    """Base for all GLEIF models: extra attributes are kept, not dropped."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class JsonApiIdentifier(GleifModel):
    """A resource linkage entry (``{"id": ..., "type": ...}``)."""

    id: str | None = None
    type: str | None = None


class JsonApiRelationship(GleifModel):
    """One entry of a resource ``relationships`` object."""

    data: JsonApiIdentifier | list[JsonApiIdentifier] | None = None
    links: dict[str, Any] | None = None


class GleifApiResource(GleifModel):
    """A flattened JSON:API resource.

    The ``attributes`` member merges into the top level in a before
    validator; ``relationships`` and ``links`` stay as dicts. ``id`` is
    optional because the completion resources carry none.
    """

    id: str | None = None
    type: str | None = None
    relationships: dict[str, JsonApiRelationship] | None = None
    links: dict[str, Any] | None = None

    @model_validator(mode="before")
    @classmethod
    def _flatten_envelope(cls, data: object) -> object:
        """Merge the ``attributes`` dict of a raw resource into the top level."""
        if not isinstance(data, dict) or "attributes" not in data:
            return data
        flat = {key: value for key, value in data.items() if key != "attributes"}
        attributes = data["attributes"]
        if isinstance(attributes, dict):
            flat.update(attributes)
        return flat


def resource_ids(relationship: JsonApiRelationship | None) -> list[str]:
    """Return the ids a relationship points at, in order."""
    if relationship is None or relationship.data is None:
        return []
    data = relationship.data
    if isinstance(data, list):
        return [item.id for item in data if item.id is not None]
    return [data.id] if data.id is not None else []


__all__ = [
    "GleifApiResource",
    "GleifModel",
    "JsonApiIdentifier",
    "JsonApiRelationship",
    "resource_ids",
]

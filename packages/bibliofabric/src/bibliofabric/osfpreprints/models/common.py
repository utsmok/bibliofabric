"""Shared model machinery for OSF Preprints JSON:API resources.

Every OSF resource travels as a JSON:API resource object with ``id``,
``type``, ``attributes``, ``relationships``, and ``links`` keys. The models
here flatten that envelope so each model exposes ``id``, every attribute
field, and the ``relationships`` and ``links`` objects at the top level.
All models allow extra fields, so attributes OSF adds stay available as
``model_extra`` after parsing.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, model_validator


class OsfModel(BaseModel):
    """Base for all OSF models: extra attributes are kept, not dropped."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class OsfLinkedId(OsfModel):
    """One resource linkage entry (``{"id": ..., "type": ...}``)."""

    id: str | None = None
    type: str | None = None


class OsfRelationship(OsfModel):
    """One entry of a resource ``relationships`` object."""

    data: OsfLinkedId | list[OsfLinkedId] | None = None
    links: dict[str, Any] | None = None


class OsfResource(OsfModel):
    """A flattened JSON:API resource.

    A raw resource object ``{"id": ..., "type": ..., "attributes": {...},
    "relationships": {...}, "links": {...}}`` validates into one model whose
    fields are ``id``, the attributes at top level, and ``relationships``
    and ``links`` as attributes of their own. Envelope keys win: an
    attribute that shares a name with ``id``, ``type``, ``links``, or
    ``relationships`` does not overwrite the envelope value. Passing an
    already-flat dict (for example ``OsfPreprint(title="x")``) also works.
    """

    id: str
    type: str | None = None
    relationships: dict[str, OsfRelationship] | None = None
    links: dict[str, Any] | None = None

    @model_validator(mode="before")
    @classmethod
    def _flatten_envelope(cls, data: object) -> object:
        """Merge the ``attributes`` dict of a raw resource into the top level."""
        if not isinstance(data, dict) or "attributes" not in data:
            return data
        flat = {
            key: value
            for key, value in data.items()
            if key not in {"attributes", "id", "type", "relationships", "links"}
        }
        flat.update(data.get("attributes") or {})
        flat["id"] = data.get("id")
        flat["type"] = data.get("type")
        flat["relationships"] = data.get("relationships")
        flat["links"] = data.get("links")
        return flat


def relationship_ids(relationship: OsfRelationship | None) -> list[str]:
    """Return the ids a relationship points at, in order."""
    data = relationship.data if relationship is not None else None
    if isinstance(data, list):
        return [item.id for item in data if item.id is not None]
    return [data.id] if data is not None and data.id is not None else []


__all__ = [
    "OsfLinkedId",
    "OsfModel",
    "OsfRelationship",
    "OsfResource",
    "relationship_ids",
]

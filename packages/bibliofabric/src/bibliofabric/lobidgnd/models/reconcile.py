"""Pydantic models for the GND reconciliation service.

The service speaks the Reconciliation Specification 0.2: the manifest
answers ``GET /reconcile`` and queries go out as an
``application/x-www-form-urlencoded`` ``queries`` parameter whose value is
a JSON object mapping query keys to query definitions.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, RootModel

from bibliofabric import SafeList


class ReconcileType(BaseModel):
    """One entity type of the reconciliation service, with its broader types."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str | None = None
    name: str | None = None
    broader: SafeList["ReconcileType"] = []


class ReconcileManifest(BaseModel):
    """The service manifest of the reconciliation endpoint."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    name: str | None = None
    identifier_space: str | None = Field(default=None, alias="identifierSpace")
    schema_space: str | None = Field(default=None, alias="schemaSpace")
    versions: SafeList[str] = []
    default_types: SafeList[ReconcileType] = Field(default=[], alias="defaultTypes")


class ReconcileQuery(BaseModel):
    """One query definition inside a reconciliation ``queries`` batch.

    ``type`` narrows the candidates to one entity type
    (``"Person"``, ``"SubjectHeading"``, ...), ``limit`` bounds the
    candidate list, and ``properties`` carries the optional property
    mappings of the specification as raw ``{"pid": ..., "v": ...}``
    objects.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    query: str
    type: str | None = None
    limit: int | None = None
    properties: list[dict[str, Any]] | None = None

    def to_body(self) -> dict[str, Any]:
        """Return the JSON form the ``queries`` parameter carries."""
        return self.model_dump(exclude_none=True)


class ReconcileCandidate(BaseModel):
    """One candidate match of a reconciliation answer."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str | None = None
    name: str | None = None
    score: float | None = None
    match: bool | None = None
    type: SafeList[ReconcileType] = []


class ReconcileQueryResult(BaseModel):
    """The candidate list of one query inside the batch."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    result: SafeList[ReconcileCandidate] = []


class ReconcileResponse(RootModel[dict[str, ReconcileQueryResult]]):
    """The whole answer body, keyed by the query keys of the request."""

    model_config = ConfigDict(populate_by_name=True)

    def candidates(self, key: str) -> list[ReconcileCandidate]:
        """Return the candidates of one query key, or an empty list."""
        entry = self.root.get(key)
        return entry.result if entry is not None else []


ReconcileType.model_rebuild()

__all__ = [
    "ReconcileCandidate",
    "ReconcileManifest",
    "ReconcileQuery",
    "ReconcileQueryResult",
    "ReconcileResponse",
    "ReconcileType",
]

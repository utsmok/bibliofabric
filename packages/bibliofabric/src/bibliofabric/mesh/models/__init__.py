"""Models for the MeSH RDF API.

The lookup routes answer JSON arrays of ``{"resource": ..., "label": ...}``
objects; the record routes answer JSON-LD documents whose predicate keys
stay unmodeled (``extra="allow"`` absorbs them). The SPARQL models live
once in the core (:mod:`bibliofabric.sparql`); every SPARQL client imports
them from there.
"""

from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bibliofabric.sparql import (
    SparqlBinding,
    SparqlBindingValue,
    SparqlHead,
    SparqlResult,
    SparqlResults,
)


class _MeshModel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)


class JsonLdText(_MeshModel):
    """One language-tagged JSON-LD literal (``{"@language": ..., "@value": ...}``)."""

    value: str = Field(alias="@value")
    language: str | None = Field(default=None, alias="@language")


class LookupHit(_MeshModel):
    """One hit of a lookup route: the resource URI and its preferred label."""

    resource: str
    label: str


class DescriptorTerm(_MeshModel):
    """One entry term of a descriptor in the ``details`` route."""

    resource: str
    label: str
    preferred: bool


class DescriptorDetails(_MeshModel):
    """The ``lookup/details`` answer: the descriptor, its terms, and its links."""

    descriptor: str
    terms: list[DescriptorTerm] = []
    qualifiers: list[LookupHit] = []
    seealso: list[LookupHit] = []


class MeshRecord(_MeshModel):
    """One MeSH record from ``/{id}.json`` (RDF served as JSON-LD).

    ``@id`` names the resource and ``@type`` its vocabulary class
    (``vocab#TopicalDescriptor``, ``vocab#Qualifier``, ``vocab#Term``,
    ``vocab#SCR_Chemical``, and their siblings). Every predicate stays
    under its JSON-LD key through ``extra="allow"``; values are plain
    strings, numbers, booleans, :class:`JsonLdText` literals, lists of
    resource URI strings, or lists of literals.

    A descriptor record carries ``identifier`` and ``label`` at the top
    level; a term record carries ``prefLabel`` instead of ``label``, so
    read the label through :attr:`label_text`.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)
    resource: str = Field(alias="@id")
    record_type: str = Field(alias="@type")
    identifier: str | None = None
    label: JsonLdText | str | None = None

    @model_validator(mode="after")
    def _check_present(self) -> Self:
        if not self.resource:
            raise ValueError("A MeSH record must carry a non-empty '@id'.")
        return self

    @property
    def label_text(self) -> str | None:
        """Return the record label as plain text, or ``None`` when absent.

        Reads ``label`` (descriptors, qualifiers, supplementary concepts)
        and falls back to ``prefLabel`` (terms); both are JSON-LD literals.
        """
        for name in ("label", "prefLabel"):
            value = getattr(self, name, None)
            if isinstance(value, JsonLdText):
                return value.value
            if isinstance(value, dict) and isinstance(value.get("@value"), str):
                return value["@value"]
            if isinstance(value, str):
                return value
        return None


__all__ = [
    "DescriptorDetails",
    "DescriptorTerm",
    "JsonLdText",
    "LookupHit",
    "MeshRecord",
    "SparqlBinding",
    "SparqlBindingValue",
    "SparqlHead",
    "SparqlResult",
    "SparqlResults",
]

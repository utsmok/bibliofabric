"""Models for SPARQL 1.1 JSON results, shared by every SPARQL client.

Wikidata's query service and the OpenCitations SPARQL endpoint both answer
``format=json``/``sparql-results+json`` with the same envelope: a ``head``
carrying the variables, a ``results`` member with ``bindings`` rows for
``SELECT``, or a ``boolean`` for ``ASK``.
"""

from typing import Any, Self

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, model_validator


class _SparqlModel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)


class SparqlBindingValue(_SparqlModel):
    """One typed term of a result row.

    ``type`` is one of ``uri``, ``literal``, ``bnode`` (SPARQL 1.1 JSON),
    plus the Wikidata extensions ``literal-ext`` and ``unknown``. Literal
    terms carry ``xml:lang`` for language-tagged literals and ``datatype``
    (an XSD datatype IRI) for typed ones.
    """

    type: str
    value: str
    xml_lang: str | None = Field(
        default=None, validation_alias=AliasChoices("xml_lang", "xml:lang")
    )
    datatype: str | None = None


SparqlBinding = dict[str, SparqlBindingValue]
"""One result row: variable name to typed term."""


class SparqlResults(_SparqlModel):
    """The ``results`` member with its ``bindings`` rows."""

    bindings: list[SparqlBinding] = []


class SparqlHead(_SparqlModel):
    """The ``head`` member with the result variables."""

    vars: list[str] = []


class SparqlResult(_SparqlModel):
    """A typed SPARQL 1.1 JSON result.

    A ``SELECT`` answer carries ``results``; an ``ASK`` answer carries
    ``boolean`` instead. Exactly one of the two is present. Some endpoints
    (OpenCitations) add a ``meta`` object with query timing.
    """

    head: SparqlHead
    results: SparqlResults | None = None
    boolean: bool | None = None
    meta: dict[str, Any] = {}

    @model_validator(mode="after")
    def _check_answer_kind(self) -> Self:
        if (self.results is None) == (self.boolean is None):
            raise ValueError(
                "A SPARQL result carries exactly one of 'results' (SELECT) "
                "or 'boolean' (ASK)."
            )
        return self

    def rows(self) -> list[dict[str, str]]:
        """Return the bindings as plain ``variable -> value`` strings.

        An ``ASK`` answer has no bindings, so this returns ``[]``.
        """
        if self.results is None:
            return []
        return [
            {variable: term.value for variable, term in binding.items()}
            for binding in self.results.bindings
        ]


__all__ = [
    "SparqlBinding",
    "SparqlBindingValue",
    "SparqlHead",
    "SparqlResult",
    "SparqlResults",
]

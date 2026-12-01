"""Pydantic filter models for the HAL client.

Every criterion becomes one Solr ``fq`` clause on the aliased index field;
sequence values OR inside parentheses. A criterion value can carry any Solr
query fragment, so ranges pass through as strings (for example
``"producedDateY_i:[2000 TO 2013]"``). Unknown keys are kept
(``extra="allow"``) and serialize as their own ``fq`` clauses, which gives
the raw ``fq`` escape hatch.
"""

from collections.abc import Mapping
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList
from bibliofabric.filters import StrFilter

_PRESENCE = '["" TO *]'


class DocumentFilters(BaseModel):
    """Filters for the ``/search/`` document index.

    The aliases are the Solr field names of the HAL index; the documentation
    lists the full schema at ``https://api.archives-ouvertes.fr/docs/search``.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    doc_type: StrFilter = Field(None, alias="docType_s")
    """Document type codes: ``ART``, ``COMM``, ``COUV``, ``THESE``, ``HDR``, ..."""
    submit_type: StrFilter = Field(None, alias="submitType_s")
    """``file``, ``notice``, or ``file+notice``."""
    domain: StrFilter = Field(None, alias="domain_s")
    """HAL domain codes, for example ``chim`` or ``info.info-io``."""
    primary_domain: StrFilter = Field(None, alias="primaryDomain_s")
    collection: StrFilter = Field(None, alias="collCode_s")
    """Collection codes, for example ``FRANCE-GRILLES``."""
    portal_instance: StrFilter = Field(None, alias="instance_s")
    """Portal instance code, for example ``tel`` or ``hal``."""
    language: StrFilter = Field(None, alias="language_s")
    """ISO 639 codes, for example ``en`` or ``fr``."""
    year: StrFilter = Field(None, alias="producedDateY_i")
    """Production year, one value or a Solr range (``[2000 TO 2013]``)."""
    submitted_year: StrFilter = Field(None, alias="submittedDateY_i")
    author_id_hal: StrFilter = Field(None, alias="authIdHal_s")
    author_id: StrFilter = Field(None, alias="authIdHal_i")
    structure_id: StrFilter = Field(None, alias="structId_i")
    journal_id: StrFilter = Field(None, alias="journalId_i")
    project_reference: StrFilter = Field(None, alias="projectReference_s")
    keyword: SafeList[str] = Field(default_factory=list, alias="keyword_s")
    has_doi: bool | None = Field(None, alias="has_doi")
    """Presence filter: ``doiId_s:["" TO *]`` or its negation."""
    open_access: bool | None = Field(None, alias="openAccess_bool")
    in_press: bool | None = Field(None, alias="inPress_bool")


def _format_scalar(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _fq_values(alias: str, value: Any) -> list[str]:
    """Render one filter criterion as ``alias:value`` OR-clauses."""
    if isinstance(value, (list, tuple)):
        if not value:
            return []
        quoted = " OR ".join(_format_scalar(item) for item in value)
        return [f"{alias}:({quoted})"]
    return [f"{alias}:{_format_scalar(value)}"]


def _presence(alias: str, *, value: bool) -> str:
    """Render the Solr has-value clause of one field, negated when ``False``."""
    term = f"{alias}:{_PRESENCE}"
    return term if value else f"-{term}"


def _dump_filters(filters: BaseModel | Mapping[str, Any]) -> dict[str, Any]:
    if isinstance(filters, BaseModel):
        return filters.model_dump(exclude_none=True, by_alias=True)
    return {key: value for key, value in filters.items() if value is not None}


def fq_clauses(filters: BaseModel | Mapping[str, Any]) -> list[str]:
    """Render filter criteria as Solr ``fq`` clauses, in order."""
    clauses: list[str] = []
    for alias, value in _dump_filters(filters).items():
        clauses.extend(_fq_values(alias, value))
    return clauses


def serialize_document_filters(filters: DocumentFilters) -> dict[str, str]:
    """Render one ANDed ``fq`` string, with presence filters spelled out."""
    dumped = filters.model_dump(exclude_none=True, by_alias=True)
    dumped.pop("has_doi", None)
    clauses: list[str] = []
    for alias, value in dumped.items():
        clauses.extend(_fq_values(alias, value))
    if filters.has_doi is not None:
        clauses.append(_presence("doiId_s", value=filters.has_doi))
    return {"fq": " AND ".join(clauses)} if clauses else {}


__all__ = ["DocumentFilters", "fq_clauses", "serialize_document_filters"]

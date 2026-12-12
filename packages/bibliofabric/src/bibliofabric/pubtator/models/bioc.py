"""Pydantic models of the BioC JSON annotation export.

PubTator 3 serves the BioC JSON inside a ``{"PubTator3": [...]}`` envelope;
the passage infons vary per section and stay raw dictionaries, while the
annotation and relation infons carry the normalized entity and are typed.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList

_SharedConfig = ConfigDict(extra="allow", populate_by_name=True)


class BiocLocation(BaseModel):
    """One text span of an annotation: the passage-relative offset and length."""

    model_config = _SharedConfig

    offset: int | None = None
    length: int | None = None


class BiocEntity(BaseModel):
    """The normalized entity behind an annotation or a relation role.

    ``normalized_id`` is an NCBI Gene id for genes, a MeSH id for diseases
    and chemicals, a taxonomy id for species, and an rs id for variants, so
    the field accepts both integers and strings. Annotation infons that name
    no entity (for example an unnormalized species mention) leave the
    identifier fields ``None``.
    """

    model_config = _SharedConfig

    identifier: str | None = None
    """The upstream identifier string, for example ``MESH:D009298`` or ``1080``."""
    type: str | None = None
    """Concept kind, for example ``Gene``, ``Disease``, ``Chemical``,
    ``Species``, ``Variant``, or ``CellLine``."""
    valid: bool | None = None
    """Whether the mention resolved to a database entity."""
    normalized: list[int | str] | None = None
    database: str | None = None
    """The normalization database, for example ``ncbi_gene`` or ``ncbi_mesh``."""
    normalized_id: int | str | None = None
    biotype: str | None = None
    name: str | None = None
    """The preferred name of the normalized entity."""
    accession: str | None = None
    """The ``@TYPE_name`` search key of the entity, for example ``@GENE_CFTR``."""


class BiocAnnotation(BaseModel):
    """One text-mined annotation: a mention of an entity in a passage."""

    model_config = _SharedConfig

    id: str | None = None
    infons: BiocEntity | None = None
    text: str | None = None
    """The exact text of the mention."""
    locations: SafeList[BiocLocation] = []


class BiocRelationInfons(BaseModel):
    """The typed pair of a document-level relation."""

    model_config = _SharedConfig

    type: str | None = None
    """Relation kind, for example ``associate``, ``inhibit``, or ``treat``."""
    score: str | None = None
    role1: BiocEntity | None = None
    role2: BiocEntity | None = None


class BiocRelation(BaseModel):
    """One typed relation between two entities of a document."""

    model_config = _SharedConfig

    id: str | None = None
    infons: BiocRelationInfons | None = None


class BiocRelationDisplay(BaseModel):
    """One entry of a document's ``relations_display`` list.

    ``name`` packs the relation into one string, for example
    ``associate|@DISEASE_Nasal_Polyps|@GENE_CFTR``.
    """

    model_config = _SharedConfig

    name: str | None = None


class BiocPassage(BaseModel):
    """One section of a document: title, abstract, or a full-text passage.

    The ``infons`` dictionary varies per section type (section type, journal
    metadata, author names, figure captions) and stays raw. BioC sentences
    share the passage structure, so ``sentences`` holds the same model.
    """

    model_config = _SharedConfig

    infons: dict[str, Any] = Field(default_factory=dict)
    offset: int | None = None
    text: str | None = None
    sentences: SafeList["BiocPassage"] = []
    annotations: SafeList[BiocAnnotation] = []
    relations: SafeList[BiocRelation] = []


class BiocDocument(BaseModel):
    """One annotated publication of the BioC JSON export.

    ``id`` is the PMID of an abstract-only document and the digits of the
    PMCID when ``full=true`` retrieved the full text (``_id`` keeps the
    composite ``pmid|pmcid`` form either way). ``pmcid`` is ``None`` unless
    the document carries PMC full text.
    """

    model_config = _SharedConfig

    composite_id: str | None = Field(default=None, alias="_id")
    id: str | None = None
    infons: dict[str, Any] = Field(default_factory=dict)
    passages: SafeList[BiocPassage] = []
    relations: SafeList[BiocRelation] = []
    pmid: int | None = None
    pmcid: str | None = None
    meta: dict[str, Any] = Field(default_factory=dict)
    date: str | None = None
    """Publication date as an ISO timestamp string."""
    journal: str | None = None
    authors: SafeList[str] = []
    relations_display: SafeList[BiocRelationDisplay] = []


class BiocExport(BaseModel):
    """The ``{"PubTator3": [...]}`` envelope of the BioC JSON export route."""

    model_config = _SharedConfig

    documents: SafeList[BiocDocument] = Field(default=[], alias="PubTator3")

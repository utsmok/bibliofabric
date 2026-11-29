"""Pydantic models for Semantic Scholar authors.

Fields use snake_case; each carries the wire name as a validation alias
(``author_id`` accepts ``authorId``).
"""

from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList, SafeStr

if TYPE_CHECKING:
    from .paper import Paper

# The parent module rebuilds Author.papers' forward reference once Paper exists.

_MODEL_CONFIG = ConfigDict(extra="allow", populate_by_name=True)


class NormalizedAffiliation(BaseModel):
    """One ROR-based affiliation of an author.

    The field is key-gated upstream: a keyless request that asks for
    ``normalizedAffiliations`` answers HTTP 400, so the shape follows the
    published schema.
    """

    ror_id: SafeStr | None = Field(default=None, alias="rorId")
    ror_display_name: SafeStr | None = Field(default=None, alias="rorDisplayName")

    model_config = _MODEL_CONFIG


class Author(BaseModel):
    """A Semantic Scholar author record.

    Like papers, authors answer ``authorId`` (plus ``name`` on search
    routes) even without ``fields``; every other field appears only when
    the caller asks for it. ``aliases`` and ``normalizedAffiliations``
    are key-gated upstream: keyless requests that ask for them answer
    HTTP 400.
    """

    author_id: SafeStr | None = Field(default=None, alias="authorId")
    external_ids: dict[str, Any] | None = Field(default=None, alias="externalIds")
    url: SafeStr | None = None
    name: SafeStr | None = None
    aliases: SafeList[str] = []
    affiliations: SafeList[str] = []
    normalized_affiliations: SafeList[NormalizedAffiliation] = Field(
        default=[], alias="normalizedAffiliations"
    )
    homepage: SafeStr | None = None
    paper_count: int | None = Field(default=None, alias="paperCount")
    citation_count: int | None = Field(default=None, alias="citationCount")
    h_index: int | None = Field(default=None, alias="hIndex")
    papers: SafeList["Paper"] = []

    model_config = _MODEL_CONFIG


__all__ = ["Author", "NormalizedAffiliation"]

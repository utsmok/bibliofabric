"""Pydantic models for Semantic Scholar snippet search.

Snippets are excerpts of roughly 500 words drawn from a paper's title,
abstract, and body text. A match carries the snippet text, its location
annotations, a relevance score, and a minimal paper record. Fields use
snake_case; each carries the wire name as a validation alias
(``snippet_kind`` accepts ``snippetKind``).
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bibliofabric import SafeList, SafeStr

#: The legacy array form of ``snippetOffset`` carries exactly two entries:
#: ``start`` and ``end``.
_OFFSET_ARRAY_ENTRIES = 2

_MODEL_CONFIG = ConfigDict(extra="allow", populate_by_name=True)


class Sentence(BaseModel):
    """A sentence span inside the snippet, as character offsets."""

    start: int | None = None
    end: int | None = None

    model_config = _MODEL_CONFIG


class RefMention(BaseModel):
    """A reference mention span, with the corpus id of the mentioned paper."""

    start: int | None = None
    end: int | None = None
    matched_paper_corpus_id: int | None = Field(
        default=None, alias="matchedPaperCorpusId"
    )

    model_config = _MODEL_CONFIG


class SnippetAnnotations(BaseModel):
    """The sentence and reference-mention annotations of one snippet."""

    sentences: SafeList[Sentence] = []
    ref_mentions: SafeList[RefMention] = Field(default=[], alias="refMentions")

    model_config = _MODEL_CONFIG


class SnippetOffset(BaseModel):
    """The character range a snippet covers in its source text.

    The published spec answers an object (``{"start": int, "end": int}``);
    payloads captured during the study carry a two-entry
    ``[start, end]`` array. Both validate into this model.
    """

    start: int | None = None
    end: int | None = None

    model_config = _MODEL_CONFIG

    @model_validator(mode="before")
    @classmethod
    def _accept_array(cls, value: Any) -> Any:
        """Turn the legacy ``[start, end]`` array into the object form."""
        if isinstance(value, list) and len(value) == _OFFSET_ARRAY_ENTRIES:
            return {"start": value[0], "end": value[1]}
        return value


class Snippet(BaseModel):
    """One text excerpt with its kind, section, and annotations."""

    text: SafeStr | None = None
    snippet_kind: SafeStr | None = Field(default=None, alias="snippetKind")
    section: SafeStr | None = None
    snippet_offset: SnippetOffset | None = Field(default=None, alias="snippetOffset")
    annotations: SnippetAnnotations | None = None

    model_config = _MODEL_CONFIG


class SnippetPaper(BaseModel):
    """The minimal paper record attached to a snippet match.

    ``authors`` holds the names as strings on the captured payloads, and
    also accepts the minimal author objects the published spec types.
    """

    corpus_id: int | None = Field(default=None, alias="corpusId")
    title: SafeStr | None = None
    authors: SafeList[Any] = []
    open_access_info: dict[str, Any] | None = Field(
        default=None, alias="openAccessInfo"
    )

    model_config = _MODEL_CONFIG


class SnippetMatch(BaseModel):
    """One snippet-search hit."""

    snippet: Snippet | None = None
    score: float | None = None
    paper: SnippetPaper | None = None

    model_config = _MODEL_CONFIG


class SnippetSearchResult(BaseModel):
    """The envelope of ``/snippet/search``."""

    data: SafeList[SnippetMatch] = []
    retrieval_version: int | str | None = Field(default=None, alias="retrievalVersion")

    model_config = _MODEL_CONFIG


__all__ = [
    "RefMention",
    "Sentence",
    "Snippet",
    "SnippetAnnotations",
    "SnippetMatch",
    "SnippetOffset",
    "SnippetPaper",
    "SnippetSearchResult",
]

"""Pydantic models for Semantic Scholar snippet search.

Snippets are excerpts of roughly 500 words drawn from a paper's title,
abstract, and body text. A match carries the snippet text, its location
annotations, a relevance score, and a minimal paper record.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, model_validator

from bibliofabric import SafeList, SafeStr

#: The legacy array form of ``snippetOffset`` carries exactly two entries:
#: ``start`` and ``end``.
_OFFSET_ARRAY_ENTRIES = 2


class Sentence(BaseModel):
    """A sentence span inside the snippet, as character offsets."""

    start: int | None = None
    end: int | None = None

    model_config = ConfigDict(extra="allow")


class RefMention(BaseModel):
    """A reference mention span, with the corpus id of the mentioned paper."""

    start: int | None = None
    end: int | None = None
    matchedPaperCorpusId: int | None = None

    model_config = ConfigDict(extra="allow")


class SnippetAnnotations(BaseModel):
    """The sentence and reference-mention annotations of one snippet."""

    sentences: SafeList[Sentence] = []
    refMentions: SafeList[RefMention] = []

    model_config = ConfigDict(extra="allow")


class SnippetOffset(BaseModel):
    """The character range a snippet covers in its source text.

    The published spec answers an object (``{"start": int, "end": int}``);
    payloads captured during the study carry a two-entry
    ``[start, end]`` array. Both validate into this model.
    """

    start: int | None = None
    end: int | None = None

    model_config = ConfigDict(extra="allow")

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
    snippetKind: SafeStr | None = None
    section: SafeStr | None = None
    snippetOffset: SnippetOffset | None = None
    annotations: SnippetAnnotations | None = None

    model_config = ConfigDict(extra="allow")


class SnippetPaper(BaseModel):
    """The minimal paper record attached to a snippet match."""

    corpusId: int | None = None
    title: SafeStr | None = None
    authors: SafeList[Any] = []
    openAccessInfo: dict | None = None

    model_config = ConfigDict(extra="allow")


class SnippetMatch(BaseModel):
    """One snippet-search hit."""

    snippet: Snippet | None = None
    score: float | None = None
    paper: SnippetPaper | None = None

    model_config = ConfigDict(extra="allow")


class SnippetSearchResult(BaseModel):
    """The envelope of ``/snippet/search``."""

    data: SafeList[SnippetMatch] = []
    retrievalVersion: int | str | None = None

    model_config = ConfigDict(extra="allow")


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

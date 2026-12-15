"""Typed shapes for the OpenAlex aboutness endpoint (``/text``)."""

from pydantic import BaseModel, Field
from pydantic.config import ConfigDict

from bibliofabric import SafeList

from .common import DehydratedKeyword, DehydratedTopic
from .dehydrated import DehydratedConcept


class TextAboutnessMeta(BaseModel):
    """Envelope counts of a ``/text`` answer.

    ``note`` carries the classifier's explanation when ``topics`` came
    back empty (for example a non-descriptive title).
    """

    keywords_count: int | None = None
    topics_count: int | None = None
    note: str | None = None

    model_config = ConfigDict(extra="allow")


class TextAboutness(BaseModel):
    """Aboutness assignment for free text (``GET /text``).

    ``keywords``, ``primary_topic``, and ``topics`` use the same labels
    and scores OpenAlex assigns to indexed works; every score is the
    model's confidence from 0 to 1. ``concepts`` stays declared for
    answers that still carry the deprecated entity; the current endpoint
    omits it.
    """

    keywords: SafeList[DehydratedKeyword] = Field(default_factory=list)
    primary_topic: DehydratedTopic | None = None
    topics: SafeList[DehydratedTopic] = Field(default_factory=list)
    concepts: SafeList[DehydratedConcept] = Field(default_factory=list)
    meta: TextAboutnessMeta | None = None

    model_config = ConfigDict(extra="allow")


__all__ = ["TextAboutness", "TextAboutnessMeta"]

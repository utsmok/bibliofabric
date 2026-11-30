"""Pydantic models for the CORE discovery and recommendation routes."""

from pydantic import Field

from .common import _CoreModel, _field


class DiscoveryResult(_CoreModel):
    """The best full text match for a deposit, as found by CORE."""

    full_text_link: str | None = _field("fullTextLink")
    source: str | None = _field("source")


class RecommendationRequest(_CoreModel):
    """The body of a recommendation request.

    Not a response model; :meth:`RecommendationsResource.find` builds it.
    All keys travel even when empty, because the published document marks
    them required.
    """

    text: str = Field(default="")
    limit: int | None = Field(default=None)
    identifier: str = Field(default="")
    abstract: str = Field(default="")
    authors: list[str] = Field(default_factory=list)
    title: str = Field(default="")
    result_type: str | None = Field(default=None)
    data_provider_id: int | None = Field(default=None)


__all__ = ["DiscoveryResult", "RecommendationRequest"]

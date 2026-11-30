"""Pydantic models for resolution API answers.

Every resolution answer is the envelope ``{"apiVersion": "1.0",
"errorMessage": null, "payload": ...}``; these models type the payloads.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, RootModel

from bibliofabric import SafeList, SafeStr

from .registry import Institution, Location


class Recommendation(BaseModel):
    """Why and how strongly the resolver recommends one resource."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    recommendation_index: int | None = Field(default=None, alias="recommendationIndex")
    recommendation_explanation: SafeStr | None = Field(
        default=None, alias="recommendationExplanation"
    )


class ResolvedResource(BaseModel):
    """One provider answer for a resolved compact identifier.

    The resolver sorts ``resolvedResources`` by ``recommendation.recommendationIndex``
    descending. ``compactIdentifierResolvedUrl`` is ``None`` for resources
    that currently have no working URL, and ``providerCode`` is ``""`` for
    resources without a provider code.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: int | None = None
    mir_id: SafeStr | None = Field(default=None, alias="mirId")
    provider_code: SafeStr | None = Field(default=None, alias="providerCode")
    compact_identifier_resolved_url: SafeStr | None = Field(
        default=None, alias="compactIdentifierResolvedUrl"
    )
    description: SafeStr | None = None
    institution: Institution | None = None
    location: Location | None = None
    official: bool | None = None
    resource_home_url: SafeStr | None = Field(default=None, alias="resourceHomeUrl")
    recommendation: Recommendation | None = None
    namespace_prefix: SafeStr | None = Field(default=None, alias="namespacePrefix")
    deprecated_namespace: bool | None = Field(default=None, alias="deprecatedNamespace")
    namespace_deprecation_date: datetime | None = Field(
        default=None, alias="namespaceDeprecationDate"
    )
    deprecated_resource: bool | None = Field(default=None, alias="deprecatedResource")
    resource_deprecation_date: datetime | None = Field(
        default=None, alias="resourceDeprecationDate"
    )
    render_deprecated_landing: bool | None = Field(
        default=None, alias="renderDeprecatedLanding"
    )
    protected_urls: bool | None = Field(default=None, alias="protectedUrls")
    render_protected_landing: bool | None = Field(
        default=None, alias="renderProtectedLanding"
    )
    auth_help_url: SafeStr | None = Field(default=None, alias="authHelpUrl")
    auth_help_description: SafeStr | None = Field(
        default=None, alias="authHelpDescription"
    )


class ReverseMatch(BaseModel):
    """One identifiers.org URI guess for a provider URL.

    ``lui_pattern_match`` reports whether the guessed local identifier
    matches the namespace pattern; ``similarity_score`` runs from 0 to 100.
    Both URI fields are ``None`` when the namespace pattern rejects the
    guessed identifier.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    prefix: SafeStr | None = None
    possible_idorg_url: SafeStr | None = Field(default=None, alias="possibleIdorgUrl")
    possible_idorg_curie: SafeStr | None = Field(
        default=None, alias="possibleIdorgCurie"
    )
    lui_pattern_match: bool | None = Field(default=None, alias="luiPatternMatch")
    similarity_score: float | None = Field(default=None, alias="similarityScore")


class NamespaceUsage(BaseModel):
    """Usage counts for one namespace, as reported by the statistics route."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    nb_uniq_visitors: int | None = None
    nb_visits: int | None = None


class ResolutionPayload(BaseModel):
    """The payload of a resolution answer: the resources that matched.

    On a resolution failure the payload carries empty lists instead, and
    ``parsedCompactIdentifier`` (an undocumented dict or ``None``) sits in
    the extra fields.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    resolved_resources: SafeList[ResolvedResource] = Field(
        default_factory=list, alias="resolvedResources"
    )


class Resolution(BaseModel):
    """The 200 answer of a compact identifier resolution."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    api_version: SafeStr | None = Field(default=None, alias="apiVersion")
    error_message: SafeStr | None = Field(default=None, alias="errorMessage")
    payload: ResolutionPayload | None = None


class ReverseMatches(RootModel[SafeList[ReverseMatch]]):
    """The payload of ``reverse/bySimilarity``: a list of matches."""


__all__ = [
    "NamespaceUsage",
    "Recommendation",
    "Resolution",
    "ResolutionPayload",
    "ResolvedResource",
    "ReverseMatch",
    "ReverseMatches",
]

"""Pydantic models for OSF preprint providers and their sub-resources.

Field shapes come from live payloads. The provider list route serves a
shorter attribute set than the legacy ``/preprint_providers/`` detail
alias, so every attribute missing from one shape stays optional.
"""

from datetime import datetime

from pydantic import Field

from bibliofabric import SafeList, SafeStr

from .common import OsfModel, OsfResource, relationship_ids
from .preprint import OsfSubjectRef


class OsfFooterLink(OsfModel):
    """One footer link entry of a provider (``title`` and ``url``)."""

    title: SafeStr | None = None
    url: SafeStr | None = None


class OsfPreprintProvider(OsfResource):
    """One OSF preprint provider (the legacy ``/preprint_providers/`` alias
    serves the full attribute set).

    The documented route ``/providers/preprints/`` answers the same record
    minus ``banner_path``, ``email_contact``, ``header_text``, ``logo_path``,
    ``social_facebook``, ``social_instagram``, ``social_twitter``, and
    ``subjects_acceptable``; those fields are ``None`` there.

    ``footer_links`` is an empty string when the provider has none and a
    list of link objects otherwise.
    """

    name: SafeStr | None = None
    description: SafeStr | None = None
    domain: SafeStr | None = None
    preprint_word: SafeStr | None = Field(None, alias="preprint_word")
    permissions: SafeList[str] = []
    reviews_workflow: SafeStr | None = Field(None, alias="reviews_workflow")
    allow_submissions: bool | None = Field(None, alias="allow_submissions")
    allow_commenting: bool | SafeStr | None = Field(None, alias="allow_commenting")
    advertise_on_discover_page: bool | None = Field(
        None, alias="advertise_on_discover_page"
    )
    domain_redirect_enabled: bool | None = Field(None, alias="domain_redirect_enabled")
    additional_providers: bool | list | None = Field(None, alias="additional_providers")
    advisory_board: SafeStr | None = Field(None, alias="advisory_board")
    assertions_enabled: bool | None = Field(None, alias="assertions_enabled")
    assets: dict[str, str] | None = None
    email_support: SafeStr | None = Field(None, alias="email_support")
    email_contact: SafeStr | None = Field(None, alias="email_contact")
    example: SafeStr | None = None
    facebook_app_id: SafeStr | int | None = Field(None, alias="facebook_app_id")
    footer_links: SafeStr | SafeList[OsfFooterLink] | None = Field(
        None, alias="footer_links"
    )
    header_text: SafeStr | None = Field(None, alias="header_text")
    banner_path: SafeStr | None = Field(None, alias="banner_path")
    logo_path: SafeStr | None = Field(None, alias="logo_path")
    share_publish_type: SafeStr | None = Field(None, alias="share_publish_type")
    share_source: SafeStr | None = Field(None, alias="share_source")
    reviews_comments_anonymous: bool | None = Field(
        None, alias="reviews_comments_anonymous"
    )
    reviews_comments_private: bool | None = Field(
        None, alias="reviews_comments_private"
    )
    social_facebook: SafeStr | None = Field(None, alias="social_facebook")
    social_instagram: SafeStr | None = Field(None, alias="social_instagram")
    social_twitter: SafeStr | None = Field(None, alias="social_twitter")
    subjects_acceptable: SafeList[OsfSubjectRef] = Field(
        [], alias="subjects_acceptable"
    )


class OsfLicense(OsfResource):
    """One license a provider accepts (route ``.../licenses/``)."""

    name: SafeStr | None = None
    text: SafeStr | None = None
    url: SafeStr | None = None
    required_fields: SafeList[str | dict[str, str]] = Field([], alias="required_fields")


class OsfCitationStyle(OsfResource):
    """One citation style a provider offers (route ``.../citation_styles/``)."""

    title: SafeStr | None = None
    short_title: SafeStr | None = Field(None, alias="short_title")
    summary: SafeStr | None = None
    date_parsed: datetime | None = Field(None, alias="date_parsed")


class OsfSubject(OsfResource):
    """One subject entry of a preprint or provider."""

    text: SafeStr | None = None
    taxonomy_name: SafeStr | None = Field(None, alias="taxonomy_name")

    @property
    def parent_id(self) -> str | None:
        """The id of the parent subject, if any."""
        ids = relationship_ids((self.relationships or {}).get("parent"))
        return ids[0] if ids else None


class OsfTaxonomyRef(OsfModel):
    """One parent reference inside a taxonomy record (``id`` and ``text``)."""

    id: str | None = None
    text: SafeStr | None = None


class OsfTaxonomy(OsfResource):
    """One bepress taxonomy entry of a provider (route ``.../taxonomies/``)."""

    text: SafeStr | None = None
    path: SafeStr | None = None
    share_title: SafeStr | None = Field(None, alias="share_title")
    child_count: int | None = Field(None, alias="child_count")
    parent: OsfTaxonomyRef | None = None
    parents: SafeList[OsfTaxonomyRef] = []


class OsfModerator(OsfResource):
    """One moderator entry of a provider (route needs a personal token).

    The route answers 401 without credentials, so no attribute is modeled;
    validated fields stay available as extras. The shape is unverified
    against a live answer.
    """


class OsfSubscription(OsfResource):
    """One notification subscription of a provider (route needs a token).

    The shape is unverified against a live answer.
    """


class OsfWithdrawRequest(OsfResource):
    """One withdrawal request of a provider (route needs a token).

    The shape is unverified against a live answer.
    """


__all__ = [
    "OsfCitationStyle",
    "OsfFooterLink",
    "OsfLicense",
    "OsfModerator",
    "OsfPreprintProvider",
    "OsfSubject",
    "OsfSubscription",
    "OsfTaxonomy",
    "OsfTaxonomyRef",
    "OsfWithdrawRequest",
]

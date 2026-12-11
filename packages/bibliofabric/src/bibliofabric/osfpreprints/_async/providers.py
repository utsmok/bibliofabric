"""Client for the OSF preprint provider endpoints."""

from collections.abc import Mapping, Sequence
from typing import Any
from urllib.parse import quote

from bibliofabric import OnError, Page
from bibliofabric.exceptions import ValidationError
from bibliofabric.filters import Filters

from ..dialect import OSF_MAX_PAGE_SIZE, PREPRINT_SORT_OPTIONS, PROVIDERS_DIALECT
from ..models import (
    OsfCitationStyle,
    OsfLicense,
    OsfModerator,
    OsfPreprint,
    OsfPreprintProvider,
    OsfSubject,
    OsfSubscription,
    OsfTaxonomy,
    OsfWithdrawRequest,
)
from .resources import OsfResourceBase, _require_id


class _ProviderPreprints(OsfResourceBase[OsfPreprint]):
    """The preprint list of one provider; same filters and sorts as
    ``/preprints/``."""

    model = OsfPreprint
    batch_size = 0
    _sort_options = PREPRINT_SORT_OPTIONS


class _ProviderCitationStyles(OsfResourceBase[OsfCitationStyle]):
    """The citation styles of one provider."""

    model = OsfCitationStyle
    batch_size = 0


class _ProviderLicenses(OsfResourceBase[OsfLicense]):
    """The licenses one provider accepts."""

    model = OsfLicense
    batch_size = 0


class _ProviderSubjects(OsfResourceBase[OsfSubject]):
    """The subject records of one provider."""

    model = OsfSubject
    batch_size = 0


class _ProviderTaxonomies(OsfResourceBase[OsfTaxonomy]):
    """The bepress taxonomy entries of one provider."""

    model = OsfTaxonomy
    batch_size = 0


class _ProviderModerators(OsfResourceBase[OsfModerator]):
    """The moderators of one provider; reads need a personal token."""

    model = OsfModerator
    batch_size = 0


class _ProviderSubscriptions(OsfResourceBase[OsfSubscription]):
    """The notification subscriptions of one provider; reads need a token."""

    model = OsfSubscription
    batch_size = 0


class _ProviderWithdrawRequests(OsfResourceBase[OsfWithdrawRequest]):
    """The withdrawal requests of one provider; reads need a token."""

    model = OsfWithdrawRequest
    batch_size = 0


class ProvidersResource(OsfResourceBase[OsfPreprintProvider]):
    """Client for the ``/providers/preprints/`` endpoints.

    The list route serves all providers on one page (1000 records per page
    upstream). The sub-resource methods walk their route to a full list;
    ``taxonomies()`` walks about 13 pages of 100 for a provider with the
    full bepress tree.
    """

    path = "providers/preprints/"
    model = OsfPreprintProvider
    dialect = PROVIDERS_DIALECT
    batch_size = 0

    def _scoped_path(self, id: str, suffix: str = "") -> str:
        """Return ``providers/preprints/{id}/{suffix}/`` for one sub-route."""
        pid = _require_id(f"{type(self).__name__}", id)
        base = f"providers/preprints/{quote(pid, safe='')}/"
        return f"{base}{suffix}/" if suffix else base

    async def preprints(
        self,
        id: str,
        filters: Filters = None,
        *,
        sort: str | Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[OsfPreprint]:
        """Fetch one page of one provider's preprints.

        The filters and sorts are the same as the global ``/preprints/``
        route; pass ``PreprintFilters`` from this package.
        """
        scoped = _ProviderPreprints(
            self._client, path=self._scoped_path(id, "preprints")
        )
        return await scoped.search(
            filters,
            sort=sort,
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def citation_styles(
        self, id: str, *, default: bool | None = None
    ) -> list[OsfCitationStyle]:
        """Return the citation styles one provider offers.

        ``default=True`` narrows to the styles the provider marks as
        default; the flag's effect is unverified beyond a 200 answer.
        """
        params: dict[str, str] | None = (
            {"filter[default]": "true" if default else "false"}
            if default is not None
            else None
        )
        scoped = _ProviderCitationStyles(
            self._client, path=self._scoped_path(id, "citation_styles")
        )
        return await scoped.collect(page_size=OSF_MAX_PAGE_SIZE, params=params)

    async def licenses(self, id: str) -> list[OsfLicense]:
        """Return the licenses one provider accepts."""
        scoped = _ProviderLicenses(self._client, path=self._scoped_path(id, "licenses"))
        return await scoped.collect(page_size=OSF_MAX_PAGE_SIZE)

    async def subjects(self, id: str) -> list[OsfSubject]:
        """Return the subject records one provider uses for submission."""
        scoped = _ProviderSubjects(self._client, path=self._scoped_path(id, "subjects"))
        return await scoped.collect(page_size=OSF_MAX_PAGE_SIZE)

    async def highlighted_subjects(self, id: str) -> list[OsfSubject]:
        """Return the subjects one provider highlights on its discovery page."""
        scoped = _ProviderSubjects(
            self._client, path=self._scoped_path(id, "subjects/highlighted")
        )
        return await scoped.collect(page_size=OSF_MAX_PAGE_SIZE)

    async def taxonomies(self, id: str) -> list[OsfTaxonomy]:
        """Return the full bepress taxonomy tree entries of one provider."""
        scoped = _ProviderTaxonomies(
            self._client, path=self._scoped_path(id, "taxonomies")
        )
        return await scoped.collect(page_size=OSF_MAX_PAGE_SIZE)

    async def highlighted_taxonomies(self, id: str) -> list[OsfTaxonomy]:
        """Return the taxonomy entries one provider highlights."""
        scoped = _ProviderTaxonomies(
            self._client, path=self._scoped_path(id, "taxonomies/highlighted")
        )
        return await scoped.collect(page_size=OSF_MAX_PAGE_SIZE)

    async def moderators(self, id: str) -> list[OsfModerator]:
        """Return the moderators of one provider.

        Needs an ``api_key``; the route answers 401 without credentials.
        The attribute shape is unverified against a live answer.
        """
        scoped = _ProviderModerators(
            self._client, path=self._scoped_path(id, "moderators")
        )
        return await scoped.collect(page_size=OSF_MAX_PAGE_SIZE)

    async def subscriptions(self, id: str) -> list[OsfSubscription]:
        """Return the notification subscriptions of one provider.

        Needs an ``api_key``; the shape is unverified against a live answer.
        """
        scoped = _ProviderSubscriptions(
            self._client, path=self._scoped_path(id, "subscriptions")
        )
        return await scoped.collect(page_size=OSF_MAX_PAGE_SIZE)

    async def withdraw_requests(self, id: str) -> list[OsfWithdrawRequest]:
        """Return the withdrawal requests of one provider.

        Needs an ``api_key``; the shape is unverified against a live answer.
        """
        scoped = _ProviderWithdrawRequests(
            self._client, path=self._scoped_path(id, "withdraw_requests")
        )
        return await scoped.collect(page_size=OSF_MAX_PAGE_SIZE)


__all__ = ["ProvidersResource"]

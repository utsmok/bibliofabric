"""Clients for organisation search and the per-organisation sub-routes."""

from collections.abc import Sequence
from urllib.parse import quote

from bibliofabric import OnError, ValidationError
from bibliofabric.paging import Page

from ..models.records import Fund, Organisation, Person, Project
from .resources import UKRIGTR_DIALECT, UkriGtrResource, sub_page

_ON_ERROR_DEFAULT: OnError = "raise"


class OrganisationsResource(UkriGtrResource[Organisation]):
    """Client for organisation records: ``/organisations`` queries and sub-routes."""

    path = "organisations"
    model = Organisation
    dialect = UKRIGTR_DIALECT

    async def funds(
        self,
        id: str,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = _ON_ERROR_DEFAULT,
        failures: list[ValidationError] | None = None,
        params: dict[str, object] | None = None,
    ) -> Page[Fund]:
        """Fetch one page of the fund records of an organisation."""
        return await sub_page(
            self._client,
            f"organisations/{quote(str(id), safe='')}/funds",
            Fund,
            query=query,
            sort=sort,
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def persons(
        self,
        id: str,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = _ON_ERROR_DEFAULT,
        failures: list[ValidationError] | None = None,
        params: dict[str, object] | None = None,
    ) -> Page[Person]:
        """Fetch one page of the person records of an organisation."""
        return await sub_page(
            self._client,
            f"organisations/{quote(str(id), safe='')}/persons",
            Person,
            query=query,
            sort=sort,
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def projects(
        self,
        id: str,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = _ON_ERROR_DEFAULT,
        failures: list[ValidationError] | None = None,
        params: dict[str, object] | None = None,
    ) -> Page[Project]:
        """Fetch one page of the projects of an organisation."""
        return await sub_page(
            self._client,
            f"organisations/{quote(str(id), safe='')}/projects",
            Project,
            query=query,
            sort=sort,
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=params,
        )


__all__ = ["OrganisationsResource"]

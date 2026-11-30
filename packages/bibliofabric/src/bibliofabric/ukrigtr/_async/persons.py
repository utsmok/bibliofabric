"""Clients for person search and the per-person sub-routes."""

from collections.abc import Sequence
from urllib.parse import quote

from bibliofabric import OnError, ValidationError
from bibliofabric.paging import Page

from ..models.records import Organisation, Person, Project
from .resources import UKRIGTR_DIALECT, UkriGtrResource, sub_page

_ON_ERROR_DEFAULT: OnError = "raise"


class PersonsResource(UkriGtrResource[Person]):
    """Client for person records: ``/persons`` queries and sub-routes."""

    path = "persons"
    model = Person
    dialect = UKRIGTR_DIALECT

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
        """Fetch one page of the projects of a person."""
        return await sub_page(
            self._client,
            f"persons/{quote(str(id), safe='')}/projects",
            Project,
            query=query,
            sort=sort,
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def organisations(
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
    ) -> Page[Organisation]:
        """Fetch one page of the organisations of a person."""
        return await sub_page(
            self._client,
            f"persons/{quote(str(id), safe='')}/organisations",
            Organisation,
            query=query,
            sort=sort,
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=params,
        )


__all__ = ["PersonsResource"]

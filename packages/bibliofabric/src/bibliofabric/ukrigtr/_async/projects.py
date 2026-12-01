"""Clients for project search and the per-project sub-routes."""

from collections.abc import Sequence
from urllib.parse import quote

from bibliofabric import OnError, ValidationError
from bibliofabric.exceptions import ConfigurationError
from bibliofabric.paging import Page

from ..models.outcome import Outcome
from ..models.records import Fund, Organisation, Person, Project
from ..unwrapper import GtrOutcomesUnwrapper
from .resources import UKRIGTR_DIALECT, UkriGtrResource, sub_page

_ON_ERROR_DEFAULT: OnError = "raise"
_OUTCOMES_UNWRAPPER = GtrOutcomesUnwrapper()


def _quoted(id: str) -> str:
    stripped = str(id).strip()
    if not stripped:
        raise ConfigurationError("Sub-route id must be a non-empty string.")
    return quote(stripped, safe="")


class ProjectsResource(UkriGtrResource[Project]):
    """Client for project records: ``/projects`` queries and sub-routes."""

    path = "projects"
    model = Project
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
        """Fetch one page of the fund records of a project."""
        return await sub_page(
            self._client,
            f"projects/{_quoted(id)}/funds",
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
        """Fetch one page of the person records of a project."""
        return await sub_page(
            self._client,
            f"projects/{_quoted(id)}/persons",
            Person,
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
        """Fetch one page of the organisation records of a project."""
        return await sub_page(
            self._client,
            f"projects/{_quoted(id)}/organisations",
            Organisation,
            query=query,
            sort=sort,
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def outcomes(
        self,
        id: str,
        *,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = _ON_ERROR_DEFAULT,
        failures: list[ValidationError] | None = None,
        params: dict[str, object] | None = None,
    ) -> Page[Outcome]:
        """Fetch one page of the outcome records of a project (all types merged).

        Per-type project outcome pages live on the typed outcome resources,
        for example ``client.outcomes.key_findings.for_project(id).search()``.
        """
        return await sub_page(
            self._client,
            f"projects/{_quoted(id)}/outcomes",
            Outcome,
            query=None,
            sort=None,
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=params,
            unwrapper=_OUTCOMES_UNWRAPPER,
        )


__all__ = ["ProjectsResource"]

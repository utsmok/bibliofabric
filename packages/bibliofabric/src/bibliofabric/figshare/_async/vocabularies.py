"""Client for the Figshare vocabulary routes and the institution article filter.

The vocabulary routes (``/categories``, ``/licenses``, ``/item_types``,
``/altmetric/institutions``) answer every entry in one unpaged body, so the
resources below ride the unpaged dialect: ``search()``, ``iterate()``, and
``collect()`` return the whole list in one request, and ``get()``,
``exists()``, and ``count()`` raise because the API has no single-item or
total route for them. :meth:`_UnpagedResource.list_all` is a convenience
that returns the plain list instead of a :class:`Page`.
"""

from collections.abc import Mapping
from typing import Any
from urllib.parse import quote

from pydantic import BaseModel

from bibliofabric import (
    OnError,
    attached_request,
    unsupported_operation,
    validate_model,
)
from bibliofabric._async.resources import _check_on_error
from bibliofabric.exceptions import ConfigurationError, ValidationError

from ..dialect import FIGSHARE_UNPAGED_DIALECT
from ..models import (
    FigshareAltmetricInstitution,
    FigshareArticle,
    FigshareCategory,
    FigshareItemType,
    FigshareLicense,
)
from .resources import FigshareResource


class _UnpagedResource[E: BaseModel](FigshareResource[E]):
    """Base for the unpaged vocabulary routes."""

    dialect = FIGSHARE_UNPAGED_DIALECT
    batch_size = 0

    get = unsupported_operation(
        "get", use="search() or iterate(); the API has no single-item route"
    )
    exists = unsupported_operation(
        "exists", use="search() or iterate(); the API has no single-item route"
    )
    count = unsupported_operation(
        "count",
        use="collect() and count the entries; the route answers one unpaged body",
    )

    async def list_all(
        self,
        *,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> list[E]:
        """Return every entry of the route, validated.

        Reads the unpaged body once; ``params`` passes raw query parameters
        for routes that accept any.
        """
        _check_on_error(on_error)
        query_params = dict(params) if params else None
        response = await self._client.request("GET", self.path, params=query_params)
        body = self._client._parse_body(response)
        request = attached_request(response)
        if not isinstance(body, list):
            raise ValidationError(
                f"{self.path} answered {type(body).__name__} instead of a JSON array.",
                raw=body,
                error=ValueError("expected a JSON array"),
                request=request,
                response=response,
            )
        results: list[E] = []
        for entry in body:
            if not isinstance(entry, dict):
                continue
            try:
                results.append(
                    validate_model(
                        self.model, entry, request=request, response=response
                    )
                )
            except ValidationError as error:
                if on_error == "raise":
                    raise
                if failures is not None:
                    failures.append(error)
        return results


class CategoriesResource(_UnpagedResource):
    """Client for ``/categories``: the Figshare category taxonomy."""

    path = "categories"
    model = FigshareCategory


class LicensesResource(_UnpagedResource):
    """Client for ``/licenses``: the licenses an item can carry."""

    path = "licenses"
    model = FigshareLicense


class ItemTypesResource(_UnpagedResource):
    """Client for ``/item_types``: the item types (``figure``, ``dataset``...)."""

    path = "item_types"
    model = FigshareItemType


class AltmetricInstitutionsResource(_UnpagedResource):
    """Client for ``/altmetric/institutions``: the Figshare portals."""

    path = "altmetric/institutions"
    model = FigshareAltmetricInstitution


class InstitutionsResource(FigshareResource[FigshareArticle]):
    """Client for the public institution article filter.

    ``GET /institutions/{institution_string_id}/articles/filter-by`` lists
    the articles of one institution portal that carry a given resource
    (``resource_id``, usually the publisher DOI of the collection) and a
    ``filename``. The route answers one unpaged bare array, so ``search()``
    and ``count()`` do not fit it; use :meth:`filter_by`.
    """

    path = "institutions"
    model = FigshareArticle
    batch_size = 0

    get = unsupported_operation(
        "get", use="filter_by(); the API has no single-item route"
    )
    exists = unsupported_operation(
        "exists", use="filter_by(); the API has no single-item route"
    )
    search = unsupported_operation(
        "search", use="filter_by(); the route requires resource_id and filename"
    )
    iterate = unsupported_operation(
        "iterate", use="filter_by(); the route answers one unpaged body"
    )
    collect = unsupported_operation(
        "collect", use="filter_by(); the route answers one unpaged body"
    )
    first = unsupported_operation(
        "first", use="filter_by(); the route answers one unpaged body"
    )
    count = unsupported_operation(
        "count",
        use="filter_by() and count the entries; the route answers one body",
    )

    async def filter_by(
        self,
        institution: str,
        *,
        resource_id: str,
        filename: str,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> list[FigshareArticle]:
        """List the articles of ``institution`` filtered by resource and filename.

        ``institution`` is the string id of the portal (for example
        ``lboro``); ``resource_id`` and ``filename`` are required upstream.
        """
        _check_on_error(on_error)
        wanted_institution = institution.strip()
        wanted_resource = resource_id.strip()
        wanted_filename = filename.strip()
        if not wanted_institution or "/" in wanted_institution:
            raise ConfigurationError(
                f"{institution!r} is not a Figshare institution string id."
            )
        if not wanted_resource:
            raise ConfigurationError("resource_id must be a non-empty string.")
        if not wanted_filename:
            raise ConfigurationError("filename must be a non-empty string.")
        query_params: dict[str, Any] = {
            "resource_id": wanted_resource,
            "filename": wanted_filename,
        }
        if params:
            query_params.update(params)
        response = await self._client.request(
            "GET",
            f"institutions/{quote(wanted_institution, safe='')}/articles/filter-by",
            params=query_params,
        )
        body = self._client._parse_body(response)
        request = attached_request(response)
        if not isinstance(body, list):
            raise ValidationError(
                f"The institution route answered {type(body).__name__} "
                "instead of a JSON array.",
                raw=body,
                error=ValueError("expected a JSON array"),
                request=request,
                response=response,
            )
        results: list[FigshareArticle] = []
        for entry in body:
            if not isinstance(entry, dict):
                continue
            try:
                results.append(
                    validate_model(
                        self.model, entry, request=request, response=response
                    )
                )
            except ValidationError as error:
                if on_error == "raise":
                    raise
                if failures is not None:
                    failures.append(error)
        return results


__all__ = [
    "AltmetricInstitutionsResource",
    "CategoriesResource",
    "InstitutionsResource",
    "ItemTypesResource",
    "LicensesResource",
]

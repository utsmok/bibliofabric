"""Resource base shared by the Dryad resources.

Dryad differs from the bibliofabric defaults in two ways: page sizes travel
in ``per_page`` (silently clamped above 100) and page numbers start at 1
(the API answers ``page=0`` with the first page, but ``_links.next`` from
there points at page 2, skipping content). There are no sort, cursor, or
select parameters anywhere.
"""

import logging
from typing import Any

import httpx
from pydantic import BaseModel

from bibliofabric import OnError, Resource, attached_request, validate_model
from bibliofabric.exceptions import ValidationError
from bibliofabric.paging import Page

from ..dialect import DRYAD_DIALECT

logger = logging.getLogger(__name__)


class DryadResource[E: BaseModel](Resource[E]):
    """Base client for Dryad resources: the shared query dialect."""

    dialect = DRYAD_DIALECT

    def _page_of[M: BaseModel](
        self,
        body: Any,
        model: type[M],
        *,
        page: int | None,
        on_error: OnError,
        failures: list[ValidationError] | None,
        response: httpx.Response,
    ) -> Page[M]:
        """Validate the embedded records of a HAL envelope into ``model``.

        Every Dryad list route answers the same envelope, so the scoped
        routes (``/datasets/{doi}/versions``, ``/versions/{id}/files``,
        ``/files/digest/{digest}``, ``/datasets``) share one wrapper.
        """
        unwrapper = self._client._unwrapper
        request = attached_request(response)
        results: list[M] = []
        for entry in unwrapper.results(body):
            try:
                results.append(
                    validate_model(model, entry, request=request, response=response)
                )
            except ValidationError as error:
                if on_error == "raise":
                    raise
                if failures is not None:
                    failures.append(error)
                logger.warning(
                    "Skipping record that failed %s validation: %s",
                    model.__name__,
                    error,
                )
        effective_page = page if page is not None else self.dialect.page_start
        return Page(
            results=results,
            total=unwrapper.total(body),
            next_cursor=None,
            page=effective_page,
            meta=unwrapper.meta(body),
        )


__all__ = ["DryadResource"]

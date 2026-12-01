"""The document resource: ``PerformSearch`` queries and dcdocid lookups."""

from collections.abc import Mapping, Sequence
from typing import Any

from bibliofabric import attached_request
from bibliofabric.exceptions import ConfigurationError, NotFoundError

from ..dialect import BASE_SEARCH_PATH
from ..models.document import Document
from .resources import BaseResource


class DocumentsResource(BaseResource[Document]):
    """Search and retrieve BASE documents.

    The interface has one search route, so ``get()`` resolves a ``dcdocid``
    through a one-record search, ``exists()`` reuses ``get()``, and
    ``batch_get`` is disabled: the interface has no route that returns many
    records by id in one call.
    """

    model = Document
    batch_size = 0

    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Document:
        """Fetch one document by its ``dcdocid``.

        The lookup runs as ``query=dcdocid:<id>`` with ``hits=1``; an empty
        result raises :class:`NotFoundError`.
        """
        doc_id = self._normalize_id(str(id))
        if not doc_id:
            raise ConfigurationError("get() requires a non-empty dcdocid.")
        query_params: dict[str, Any] = {
            **self._default_params(),
            **(params or {}),
        }
        if select is not None and select:
            if self.dialect.select_param is None:
                raise ConfigurationError(
                    f"{type(self).__name__} does not support field selection "
                    "(dialect.select_param is None)."
                )
            query_params[self.dialect.select_param] = ",".join(select)
        query_params["query"] = f"dcdocid:{doc_id}"
        query_params["hits"] = "1"
        response = await self._client.request(
            "GET", BASE_SEARCH_PATH, params=query_params
        )
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            records = self._unwrapper.results(body)
        if not records:
            raise NotFoundError(
                f"No BASE document with dcdocid {id!r}.", response=response
            )
        return self._validate(
            records[0], request=attached_request(response), response=response
        )

    async def exists(
        self,
        id: str | int,
        *,
        params: Mapping[str, Any] | None = None,
    ) -> bool:
        """Return ``True`` when a document with this ``dcdocid`` exists.

        The probe reuses :meth:`get` because the interface answers every
        ``HEAD`` with an error: the script has no per-id route.
        """
        try:
            await self.get(id, params=params)
        except NotFoundError:
            return False
        return True


__all__ = ["DocumentsResource"]

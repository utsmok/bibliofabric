"""Client for the NASA ADS stored-query (vault) read endpoints.

The vault service stores a search query under a query id (``qid``) and can
run it again later. This resource wraps the two documented read routes:
``GET /vault/query/{queryId}`` returns the stored information about a query,
and ``GET /vault/execute_query/{queryId}`` runs it and answers with the same
Solr envelope as the search API. Saving a query is the ``POST /vault/query``
write route and stays unwrapped; a caller stores queries through the ADS
interface or its own ``POST`` call and then reads and executes them here.

Sources: the ``vault.yaml`` OpenAPI service in the ``adsabs-dev-api``
repository (its examples document both answer shapes).
"""

import json
from collections.abc import Mapping, Sequence
from typing import Any, override
from urllib.parse import quote

from bibliofabric import (
    ConfigurationError,
    Page,
    attached_request,
    unsupported_operation,
)
from bibliofabric.exceptions import validate_model

from ..dialect import NASADS_DIALECT
from ..models import Doc, StoredQuery
from .resources import NasAdsResource


class VaultResource(NasAdsResource[StoredQuery]):
    """Client for the ``vault/query`` read endpoints."""

    path = "vault/query"
    model = StoredQuery
    dialect = NASADS_DIALECT

    search = unsupported_operation("search", use="execute()")
    iterate = unsupported_operation("iterate", use="execute()")
    count = unsupported_operation("count", use="execute()")
    collect = unsupported_operation("collect", use="execute()")
    first = unsupported_operation("first", use="execute()")
    batch_get = unsupported_operation("batch_get", use="execute()")
    exists = unsupported_operation("exists", use="get()")

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> StoredQuery:
        """Return the stored information about one query.

        The answer carries ``numfound`` (the count of the last execution,
        current only right after a store or execute), ``qid``, and the
        serialized query parameters. An unknown query id raises
        :class:`NotFoundError`.
        """
        if select is not None:
            raise ConfigurationError(
                "vault.get() takes no field selection; the stored query "
                "carries its own parameters."
            )
        normalized = self._normalize_id(str(id))
        if not normalized:
            raise ConfigurationError("vault.get() requires a non-empty query id.")
        response = await self._client.request(
            "GET",
            f"{self.path}/{quote(normalized, safe='')}",
            params=params,
        )
        parsed = self._client._parse_body(response)
        return validate_model(
            StoredQuery,
            parsed,
            request=attached_request(response),
            response=response,
        )

    async def execute(
        self,
        id: str | int,
        *,
        override: Mapping[str, Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[Doc]:
        """Run a stored query through ``GET /vault/execute_query/{id}``.

        The answer is the same Solr envelope the search API returns. Paging
        and other parameters come from the stored query itself; ``override``
        replaces parts of it, sent as the documented ``jsonobj`` header.
        """
        normalized = str(id).strip()
        if not normalized:
            raise ConfigurationError("vault.execute() requires a non-empty query id.")
        headers = {"jsonobj": json.dumps(dict(override))} if override else None
        response = await self._client.request(
            "GET",
            f"vault/execute_query/{quote(normalized, safe='')}",
            params=params,
            headers=headers,
        )
        body = self._client._parse_body(response)
        request = attached_request(response)
        with self._unwrap_context(response):
            records = [
                validate_model(Doc, item, request=request, response=response)
                for item in self._unwrapper.results(body)
            ]
            return Page(
                results=records,
                total=self._unwrapper.total(body),
                next_cursor=self._unwrapper.next_cursor(body),
                meta=self._unwrapper.meta(body),
            )


__all__ = ["VaultResource"]

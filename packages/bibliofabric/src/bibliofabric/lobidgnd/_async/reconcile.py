"""Client for the GND reconciliation service at ``/reconcile``."""

import json
from collections.abc import Mapping
from typing import Any

from bibliofabric import validate_model

from ..dialect import LOBIDGND_DIALECT
from ..models import (
    ReconcileManifest,
    ReconcileQuery,
    ReconcileResponse,
)
from .resources import LobidGndResource


class ReconcileResource(LobidGndResource[ReconcileManifest]):
    """Client for the Reconciliation Specification 0.2 endpoint.

    :meth:`manifest` reads the service description; :meth:`query` sends
    one or more named queries as one ``application/x-www-form-urlencoded``
    ``queries`` parameter and returns the candidates of every query key.
    """

    path = "reconcile"
    model = ReconcileManifest
    dialect = LOBIDGND_DIALECT

    async def manifest(self) -> ReconcileManifest:
        """Return the service manifest (name, type tree, versions)."""
        response = await self._client.request("GET", self.path)
        body = self._client._parse_body(response)
        return validate_model(
            ReconcileManifest,
            body,
            request=response.request,
            response=response,
        )

    async def query(
        self,
        queries: Mapping[str, ReconcileQuery | Mapping[str, Any]],
    ) -> ReconcileResponse:
        """Run a reconciliation batch and return the keyed answers.

        ``queries`` maps query keys to :class:`ReconcileQuery` models (or
        raw mappings with the same keys). The keys come back as the keys
        of the answer; ``response.candidates("q0")`` returns the
        candidates of one query. The endpoint is a read-only POST, so the
        request is retried.
        """
        payload = {
            key: value.to_body() if isinstance(value, ReconcileQuery) else dict(value)
            for key, value in queries.items()
        }
        response = await self._client.request(
            "POST",
            self.path,
            data={"queries": json.dumps(payload)},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            retry=True,
        )
        body = self._client._parse_body(response)
        return validate_model(
            ReconcileResponse,
            body,
            request=response.request,
            response=response,
        )


__all__ = ["ReconcileResource"]

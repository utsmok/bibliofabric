"""The partner-scoped ``/mes/`` routes of the Mir@bel API.

The three routes answer only with a partner key (the ``partenaire`` query
parameter a Mir@bel partner activates on their administration page). This
module was written from the published OpenAPI description; the routes need
credentials this client does not hold, so no call of it has been verified
against the live API.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel

from bibliofabric import ConfigurationError, attached_request, validate_model
from bibliofabric.filters import serialize_bool

from ..config import MirabelSettings
from ..dialect import MIRABEL_DIALECT
from ..models import Acces, AccesChanges, Titre

if TYPE_CHECKING:
    from .client import MirabelClient


class MesResource:
    """Client for ``/mes/acces``, ``/mes/acces/changes``, and ``/mes/titres``.

    Every method needs a partner key: pass ``partner_key=`` or set
    ``MIRABEL_PARTNER_KEY`` in the environment or settings.
    """

    def __init__(self, client: MirabelClient) -> None:
        """Bind the resource to its API client."""
        self._client = client

    async def acces(
        self,
        *,
        possession: bool | None = None,
        abonnement: bool | None = None,
        partner_key: str | None = None,
    ) -> list[Acces]:
        """List the accesses on the partner's journals.

        ``possession`` restricts to owned titles, ``abonnement`` to
        subscribed ones; the two are mutually exclusive upstream, so pass at
        most one.
        """
        params: dict[str, Any] = self._partner_params(partner_key)
        if possession is not None:
            params["possession"] = serialize_bool(
                value=possession, style=MIRABEL_DIALECT.bool_param_style
            )
        if abonnement is not None:
            params["abonnement"] = serialize_bool(
                value=abonnement, style=MIRABEL_DIALECT.bool_param_style
            )
        return await self._fetch_list("mes/acces", params, Acces)

    async def acces_changes(
        self,
        depuis: int | str,
        *,
        possession: bool | None = None,
        abonnement: bool | None = None,
        partner_key: str | None = None,
    ) -> AccesChanges:
        """List the access changes since a timestamp or a textual date.

        ``depuis`` takes epoch seconds (``1700000000``) or a textual date as
        the API writes it (``"2019-01-20 12:30:00"``).
        """
        params: dict[str, Any] = {"depuis": depuis, **self._partner_params(partner_key)}
        if possession is not None:
            params["possession"] = serialize_bool(
                value=possession, style=MIRABEL_DIALECT.bool_param_style
            )
        if abonnement is not None:
            params["abonnement"] = serialize_bool(
                value=abonnement, style=MIRABEL_DIALECT.bool_param_style
            )
        response = await self._client.request("GET", "mes/acces/changes", params=params)
        body = self._client._parse_body(response)
        return validate_model(
            AccesChanges,
            self._unwrapped(body),
            request=attached_request(response),
            response=response,
        )

    async def titres(
        self,
        *,
        ressourceid: int | None = None,
        possession: bool | None = None,
        abonnement: bool | None = None,
        partner_key: str | None = None,
    ) -> list[Titre]:
        """List the partner's titles by possession or subscription.

        ``ressourceid`` restricts the list to one resource (platform), for
        example ``3`` for Cairn.info.
        """
        params: dict[str, Any] = self._partner_params(partner_key)
        if ressourceid is not None:
            params["ressourceid"] = ressourceid
        if possession is not None:
            params["possession"] = serialize_bool(
                value=possession, style=MIRABEL_DIALECT.bool_param_style
            )
        if abonnement is not None:
            params["abonnement"] = serialize_bool(
                value=abonnement, style=MIRABEL_DIALECT.bool_param_style
            )
        return await self._fetch_list("mes/titres", params, Titre)

    def _partner_params(self, partner_key: str | None) -> dict[str, str]:
        """Resolve the key argument against the settings; raise without one."""
        settings = self._client.settings
        configured = (
            settings.partner_key.get_secret_value()
            if isinstance(settings, MirabelSettings) and settings.partner_key
            else None
        )
        key = partner_key or configured
        if not key:
            raise ConfigurationError(
                f"{type(self).__name__} requires a partner key; pass "
                "partner_key= or set MIRABEL_PARTNER_KEY."
            )
        return {"partenaire": key}

    def _unwrapped(self, body: Any) -> Any:
        """Return the body unchanged; Mir@bel answers are unwrapped."""
        return body

    async def _fetch_list[M: BaseModel](
        self, path: str, params: Mapping[str, Any], model: type[M]
    ) -> list[M]:
        """Fetch one partner list and validate every record into ``model``."""
        response = await self._client.request("GET", path, params=params)
        body = self._client._parse_body(response)
        request = attached_request(response)
        records = body if isinstance(body, list) else []
        return [
            validate_model(model, record, request=request, response=response)
            for record in records
            if isinstance(record, dict)
        ]


__all__ = ["MesResource"]

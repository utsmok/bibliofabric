"""Resource base shared by the Mendeley Data resources.

The public API differs from the bibliofabric defaults in three ways: it has
no list or search route, so the generic list operations stay unsupported on
every resource and the OAI-PMH repository is the list route; the list
routes that exist answer bare JSON arrays, which ``_list_of`` validates;
and ``HEAD`` answers 200 with an empty body also for an unknown id, so
``exists()`` reads the record with ``GET``.
"""

from collections.abc import Sequence
from typing import Any, override

import httpx
from pydantic import BaseModel

from bibliofabric import Resource, attached_request, validate_model
from bibliofabric.exceptions import ConfigurationError, NotFoundError

from ...dialect import MENDELEY_DATA_DIALECT

_OAI_USE = "client.oai (the OAI-PMH repository lists every published dataset)"


class MendeleyDataResource[E: BaseModel](Resource[E]):
    """Base client for Mendeley Data resources: bare-array lists and ``exists()``.

    ``search``, ``iterate``, ``collect``, ``first``, and ``count`` raise
    :class:`ConfigurationError` here; each subclass names the call to use
    instead.
    """

    dialect = MENDELEY_DATA_DIALECT

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when ``id`` exists; an unknown id returns ``False``.

        Reads the record with ``GET``: the API answers ``HEAD`` with 200 and
        no body whether or not the id exists.
        """
        try:
            await self.get(id)
        except NotFoundError:
            return False
        return True

    def _list_of[M: BaseModel](
        self,
        body: Any,
        model: type[M],
        *,
        response: httpx.Response,
    ) -> list[M]:
        """Validate the records of a bare JSON array into ``model``."""
        request = attached_request(response)
        return [
            validate_model(model, record, request=request, response=response)
            for record in self._client._unwrapper.results(body)
        ]

    def _check_no_select(self, select: Sequence[str] | None) -> None:
        """Raise when a caller asks for field selection; no route projects fields."""
        if select is not None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support field selection; do not "
                "pass select."
            )

    @staticmethod
    def _check_version(version: int | None) -> None:
        """Raise when ``version`` is not a positive integer."""
        if version is not None and (isinstance(version, bool) or version < 1):
            raise ConfigurationError(
                f"version must be a positive integer, got {version!r}."
            )


__all__ = ["MendeleyDataResource"]

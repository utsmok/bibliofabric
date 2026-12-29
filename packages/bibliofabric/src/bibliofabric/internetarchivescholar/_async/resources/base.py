"""Resource bases of the Internet Archive Scholar resources.

The catalog differs from the bibliofabric defaults in three ways: an
entity is found by an alternate key through ``lookup?id_type=&id_value=``,
which answers the entity itself (HTTP 200); an entity has no list or
search route, so the generic list operations stay unsupported on every
entity resource and the lists that hang off one entity are served by
:class:`_ListResource`; and ``HEAD`` answers 405, so ``exists()`` reads
the record with ``GET``.
"""

from collections.abc import Mapping, Sequence
from typing import Any, ClassVar, override

from pydantic import BaseModel

from bibliofabric import (
    OnError,
    Page,
    Resource,
    attached_request,
    unsupported_operation,
    validate_model,
)
from bibliofabric.exceptions import (
    ConfigurationError,
    NotFoundError,
    ValidationError,
)

from ...dialect import (
    INTERNET_ARCHIVE_SCHOLAR_DIALECT,
    INTERNET_ARCHIVE_SCHOLAR_LIST_DIALECT,
)

_NO_LIST_USE = "lookup() or get()"


def _hidden_params(*, show_hidden: bool) -> dict[str, str]:
    """Return the ``show_hidden`` parameter; the API default is ``false``."""
    return {"show_hidden": "true"} if show_hidden else {}


class InternetArchiveScholarResource[E: BaseModel](Resource[E]):
    """Base of the entity resources: ``lookup`` by identifier type, ``get``, ``exists``."""

    dialect = INTERNET_ARCHIVE_SCHOLAR_DIALECT
    batch_size = 0
    lookup_id_types: ClassVar[frozenset[str]] = frozenset()
    """``id_type`` values the lookup route of this entity accepts."""

    search = unsupported_operation("search", use=_NO_LIST_USE)
    iterate = unsupported_operation("iterate", use=_NO_LIST_USE)
    collect = unsupported_operation("collect", use=_NO_LIST_USE)
    first = unsupported_operation("first", use=_NO_LIST_USE)
    count = unsupported_operation("count", use=_NO_LIST_USE)

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
        show_hidden: bool = False,
    ) -> E:
        """Fetch one entity by its uuid; 404 raises :class:`NotFoundError`.

        ``show_hidden`` includes a record the Archive hides.
        """
        query_params: dict[str, Any] = _hidden_params(show_hidden=show_hidden)
        if params is not None:
            query_params.update(params)
        return await super().get(id, select=select, params=query_params or None)

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when ``id`` exists; an unknown id returns ``False``.

        Reads the record with ``GET``: the API answers ``HEAD`` with 405.
        """
        try:
            await self.get(id)
        except NotFoundError:
            return False
        return True

    async def lookup(
        self, id_type: str, id_value: str, *, show_hidden: bool = False
    ) -> E:
        """Fetch the entity that carries ``id_value`` as an ``id_type`` identifier.

        Raises:
            ConfigurationError: ``id_type`` is not one of ``lookup_id_types``.
            NotFoundError: No entity carries the identifier.
        """
        params = {
            **self._lookup_params(id_type, id_value),
            **_hidden_params(show_hidden=show_hidden),
        }
        response = await self._client.request(
            "GET", f"{self.path}/lookup", params=params
        )
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            data = self._unwrapper.item(body)
        return self._validate(
            data, request=attached_request(response), response=response
        )

    def _lookup_params(self, id_type: str, id_value: str) -> dict[str, str]:
        """Return the lookup parameters, or raise before any request."""
        if id_type not in self.lookup_id_types:
            raise ConfigurationError(
                f"{type(self).__name__} looks an entity up by one of "
                f"{sorted(self.lookup_id_types)}, got {id_type!r}."
            )
        value = id_value.strip()
        if not value:
            raise ConfigurationError("id_value must be a non-empty identifier.")
        return {"id_type": id_type, "id_value": value}

    async def _related[M: BaseModel](
        self, model: type[M], path: str, *, show_hidden: bool = False
    ) -> M:
        """GET one related entity of ``model`` (the container or work of a release)."""
        response = await self._client.request(
            "GET", path, params=_hidden_params(show_hidden=show_hidden) or None
        )
        return validate_model(
            model,
            self._client._parse_body(response),
            request=attached_request(response),
            response=response,
        )

    async def _page[M: BaseModel](
        self,
        bound: Resource[M],
        *,
        page: int | None,
        page_size: int | None,
        show_hidden: bool,
        on_error: OnError,
        failures: list[ValidationError] | None,
        params: Mapping[str, Any] | None,
    ) -> Page[M]:
        """Fetch one page of a list route through ``bound``."""
        merged = {
            **_hidden_params(show_hidden=show_hidden),
            **(dict(params) if params else {}),
        }
        return await bound.search(
            None,
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=merged or None,
        )


class _ListResource[M: BaseModel](Resource[M]):
    """A list route bound to one entity through ``path``; pages by ``limit`` and ``offset``."""

    dialect = INTERNET_ARCHIVE_SCHOLAR_LIST_DIALECT
    batch_size = 0


__all__ = ["InternetArchiveScholarResource"]

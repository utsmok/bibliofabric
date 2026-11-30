"""Resource clients of the Mir@bel API; the source of truth for the twins."""

from collections.abc import Mapping, Sequence
from typing import Any, Literal, override

from pydantic import BaseModel

from bibliofabric import (
    ConfigurationError,
    Resource,
    attached_request,
    unsupported_operation,
    validate_model,
)
from bibliofabric.exceptions import ValidationError

from ..config import MirabelSettings
from ..dialect import MAX_FILTER_IDS, MIRABEL_DIALECT, MIRABEL_UNPAGED_DIALECT
from ..filters import AccesRevueFilters, AccesTitreFilters, serialize_01_params
from ..models import (
    Acces,
    EditeurDetail,
    Redirection,
    Revue,
    Theme,
    ThemeParRevue,
    Titre,
)

#: The detail routes answer a merged id with this 3xx family and a JSON body.
_REDIRECT_STATUSES = frozenset({300, 301, 302, 303, 307, 308})

#: Redirect hops one ``get()`` follows before giving up.
_MAX_REDIRECT_HOPS = 3


class MirabelResource[E: BaseModel](Resource[E]):
    """Shared behavior of the Mir@bel detail resources.

    The detail routes ``/titres/{id}``, ``/revues/{id}``, and
    ``/editeurs/{id}`` answer a merged id with an HTTP 3xx status and a JSON
    body naming the surviving id (:class:`bibliofabric.mirabel.Redirection`).
    :meth:`get_detail` follows that body hop by hop instead of an HTML
    location header, so the caller always receives a full record.
    """

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> E:
        """Fetch one record by its Mir@bel id, following merged-id redirects.

        An id without a record raises ``NotFoundError``. Mir@bel serves no
        field selection: ``select=`` raises ``ConfigurationError``.
        """
        if select is not None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support select=: Mir@bel "
                "has no field selection parameter."
            )
        return await self.get_detail(id, params=params)

    async def get_detail(
        self,
        id: str | int,
        *,
        params: Mapping[str, Any] | None = None,
    ) -> E:
        """Fetch one detail record, following up to three redirect hops."""
        response = await self._client.request("GET", self._item_path(id), params=params)
        for _hop in range(_MAX_REDIRECT_HOPS):
            if response.status_code not in _REDIRECT_STATUSES:
                body = self._client._parse_body(response)
                return self._validate(
                    self._unwrapper.item(body),
                    request=attached_request(response),
                    response=response,
                )
            redirection = validate_model(
                Redirection,
                self._client._parse_body(response),
                request=attached_request(response),
                response=response,
            )
            if redirection.nouvel_id is None:
                raise ConfigurationError(
                    f"{type(self).__name__} answered {response.status_code} for "
                    f"id {id!r} without a nouvelid to follow: {redirection}."
                )
            response = await self._client.request(
                "GET", self._item_path(redirection.nouvel_id), params=params
            )
        raise ConfigurationError(
            f"{type(self).__name__} redirected more than {_MAX_REDIRECT_HOPS} "
            f"times while resolving id {id!r}."
        )


class TitresResource(MirabelResource[Titre]):
    """Client for ``/titres`` and ``/titres/{id}``.

    ``search()`` pages in windows of 1000 records through the ``offset``
    parameter; ``iterate()`` and ``collect()`` walk the windows until the
    API answers a short page. The API reports no matched total, so
    ``count()`` is not available. ``batch_get(ids, field="id")`` sends the
    ids as one ``id=1,2,3`` filter of at most 200 values.
    """

    path = "titres"
    model = Titre
    dialect = MIRABEL_DIALECT
    batch_size = MAX_FILTER_IDS

    @override
    def _build_batch_params(self, field: str, values: Sequence[str]) -> dict[str, Any]:
        """Send one chunk as a comma-joined ``id`` filter."""
        if field != "id":
            raise ConfigurationError(
                f"{type(self).__name__} can batch by 'id' only, got {field!r}."
            )
        return {"id": ",".join(values)}

    @override
    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, str]:
        """Serialize filters with Mir@bel's ``1``/``0`` booleans."""
        return serialize_01_params(filters)

    @override
    def _normalize_id(self, value: str) -> str:
        """Strip whitespace; Mir@bel ids are plain integers."""
        return value.strip()

    @override
    async def first(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: Literal["raise", "skip"] = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Titre | None:
        """Return the first matching title, fetching one fixed window.

        ``/titres`` has no page-size parameter, so ``first()`` ignores
        ``page_size`` and reads the first record of the 1000-record window.
        """
        if page_size is not None:
            raise ConfigurationError(
                f"{type(self).__name__}.first() does not support page_size: "
                "/titres fixes every answer at 1000 records."
            )
        return await super().first(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=None,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )


class RevuesResource(MirabelResource[Revue]):
    """Client for ``/revues/{id}``.

    A revue is the publication history of one journal; the record embeds
    its titles. There is no revue listing or search route.
    """

    path = "revues"
    model = Revue
    dialect = MIRABEL_UNPAGED_DIALECT

    search = unsupported_operation("search", use="get(revue_id)")
    iterate = unsupported_operation("iterate", use="get(revue_id)")
    collect = unsupported_operation("collect", use="get(revue_id)")
    first = unsupported_operation("first", use="get(revue_id)")
    count = unsupported_operation("count", use="get(revue_id)")
    batch_get = unsupported_operation("batch_get", use="get(revue_id)")


class EditeursResource(MirabelResource[EditeurDetail]):
    """Client for ``/editeurs/{id}`` and ``/editeurs/idref/{idref}``.

    ``get(id)`` looks a publisher up by its Mir@bel id, ``by_idref(idref)``
    by its IdRef PPN. There is no publisher listing or search route.
    """

    path = "editeurs"
    model = EditeurDetail
    dialect = MIRABEL_UNPAGED_DIALECT

    search = unsupported_operation("search", use="get(editeur_id) or by_idref()")
    iterate = unsupported_operation("iterate", use="get(editeur_id) or by_idref()")
    collect = unsupported_operation("collect", use="get(editeur_id) or by_idref()")
    first = unsupported_operation("first", use="get(editeur_id) or by_idref()")
    count = unsupported_operation("count", use="get(editeur_id) or by_idref()")
    batch_get = unsupported_operation("batch_get", use="get(editeur_id) or by_idref()")

    async def by_idref(self, idref: str) -> EditeurDetail:
        """Fetch one publisher by its IdRef PPN (8 digits plus a check digit).

        An unknown IdRef raises ``NotFoundError``.
        """
        response = await self._client.request("GET", f"editeurs/idref/{idref.strip()}")
        body = self._client._parse_body(response)
        return self._validate(
            self._unwrapper.item(body),
            request=attached_request(response),
            response=response,
        )


class AccesResource(Resource[Acces]):
    """Client for ``/acces/revue`` and ``/acces/titres``.

    Both routes answer the complete, unpaged list of online-access records
    that match the filters. Each requires at least one criterion, so
    ``by_revue()`` and ``by_titre()`` raise ``ConfigurationError`` on an
    empty filter model. When the settings carry a partner key, it travels
    with every call and Mir@bel adds the partner-scoped fields
    (``urlproxy``, ``identifiantpartenaire``).
    """

    path = "acces/revue"
    model = Acces
    dialect = MIRABEL_UNPAGED_DIALECT

    get = unsupported_operation("get", use="by_revue() or by_titre()")
    exists = unsupported_operation("exists", use="by_revue() or by_titre()")
    search = unsupported_operation("search", use="by_revue() or by_titre()")
    iterate = unsupported_operation("iterate", use="by_revue() or by_titre()")
    collect = unsupported_operation("collect", use="by_revue() or by_titre()")
    first = unsupported_operation("first", use="by_revue() or by_titre()")
    count = unsupported_operation("count", use="by_revue() or by_titre()")
    batch_get = unsupported_operation("batch_get", use="by_revue() or by_titre()")

    @override
    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, str]:
        """Serialize filters with Mir@bel's ``1``/``0`` booleans."""
        return serialize_01_params(filters)

    async def by_revue(
        self,
        filters: AccesRevueFilters | Mapping[str, Any] | None = None,
        *,
        on_error: Literal["raise", "skip"] = "raise",
        failures: list[ValidationError] | None = None,
        partner_key: str | None = None,
    ) -> list[Acces]:
        """List the online accesses of one or several journals.

        ``filters`` accepts an :class:`AccesRevueFilters` model or a plain
        mapping; at least one criterion must be set. With ``on_error="skip"``,
        records that fail validation are recorded in ``failures`` instead of
        aborting.
        """
        query_params = self._build_filter_params(filters)
        self._require_criterion(query_params, "by_revue")
        query_params.update(self._partner_params(partner_key))
        return await self._fetch_acces("acces/revue", query_params, on_error, failures)

    async def by_titre(
        self,
        filters: AccesTitreFilters | Mapping[str, Any] | None = None,
        *,
        on_error: Literal["raise", "skip"] = "raise",
        failures: list[ValidationError] | None = None,
        partner_key: str | None = None,
    ) -> list[Acces]:
        """List the online accesses of one or several titles.

        ``filters`` accepts an :class:`AccesTitreFilters` model or a plain
        mapping; at least one criterion must be set.
        """
        query_params = self._build_filter_params(filters)
        self._require_criterion(query_params, "by_titre")
        query_params.update(self._partner_params(partner_key))
        return await self._fetch_acces("acces/titres", query_params, on_error, failures)

    def _require_criterion(self, query_params: Mapping[str, Any], method: str) -> None:
        """Reject a filter-less call; the upstream answer is an error."""
        if not query_params:
            raise ConfigurationError(
                f"{type(self).__name__}.{method} requires at least one "
                "criterion in filters."
            )

    def _partner_params(self, partner_key: str | None) -> dict[str, str]:
        """Return the ``partenaire`` parameter when a key is available."""
        settings = self._client.settings
        key = partner_key or (
            settings.partner_key if isinstance(settings, MirabelSettings) else None
        )
        return {"partenaire": key} if key else {}

    async def _fetch_acces(
        self,
        path: str,
        query_params: dict[str, str],
        on_error: Literal["raise", "skip"],
        failures: list[ValidationError] | None,
    ) -> list[Acces]:
        """Fetch and validate one complete access list."""
        response = await self._client.request("GET", path, params=query_params)
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            return self._validate_records(
                self._unwrapper.results(body),
                on_error=on_error,
                failures=failures,
                request=attached_request(response),
                response=response,
            )


class ThemesResource(Resource[Theme]):
    """Client for ``/themes``, ``/themes/revue/{id}``, ``/themes/titre/{id}``,
    and ``/themes/grappe/{id}``.

    ``search()`` answers the complete ordered taxonomy (one call, no
    paging); ``iterate()`` and ``collect()`` run over it unchanged. The
    ``by_*`` methods answer the themes anchored on one journal, title, or
    grappe.
    """

    path = "themes"
    model = Theme
    dialect = MIRABEL_UNPAGED_DIALECT

    get = unsupported_operation("get", use="search() and match on id")
    exists = unsupported_operation("exists", use="search() and match on id")
    count = unsupported_operation("count", use="search()")
    batch_get = unsupported_operation("batch_get", use="search()")

    @override
    async def first(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: Literal["raise", "skip"] = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Theme | None:
        """Return the first theme of the taxonomy, fetching the whole tree.

        ``/themes`` has no page-size parameter: ``first()`` ignores
        ``page_size`` and reads the first node of the one complete answer.
        """
        if page_size is not None:
            raise ConfigurationError(
                f"{type(self).__name__}.first() does not support page_size: "
                "/themes answers the complete taxonomy in one call."
            )
        return await super().first(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=None,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def by_revue(self, revue_id: int | str) -> list[Theme]:
        """Return the themes attributed to one journal."""
        return await self._fetch_themes(f"themes/revue/{revue_id}")

    async def by_titre(self, titre_id: int | str) -> list[Theme]:
        """Return the themes of the journal behind one title."""
        return await self._fetch_themes(f"themes/titre/{titre_id}")

    async def by_grappe(
        self, grappe_id: int | str, *, partner_key: str | None = None
    ) -> list[ThemeParRevue]:
        """Return the themes of every journal in one grappe.

        Private grappes need the partner key; pass ``partner_key=`` or set
        ``MIRABEL_PARTNER_KEY``.
        """
        key = partner_key or (
            self._client.settings.partner_key
            if isinstance(self._client.settings, MirabelSettings)
            else None
        )
        params = {"partenaire": key} if key else None
        response = await self._client.request(
            "GET", f"themes/grappe/{grappe_id}", params=params
        )
        body = self._client._parse_body(response)
        request = attached_request(response)
        records = body if isinstance(body, list) else []
        return [
            validate_model(ThemeParRevue, record, request=request, response=response)
            for record in records
            if isinstance(record, dict)
        ]

    async def _fetch_themes(self, path: str) -> list[Theme]:
        """Fetch and validate one theme list."""
        response = await self._client.request("GET", path)
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            return self._validate_records(
                self._unwrapper.results(body),
                on_error="raise",
                failures=None,
                request=attached_request(response),
                response=response,
            )


__all__ = [
    "AccesResource",
    "EditeursResource",
    "MirabelResource",
    "RevuesResource",
    "ThemesResource",
    "TitresResource",
]

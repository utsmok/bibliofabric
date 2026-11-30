"""Resource base shared by the HK-dir kanalregister resources.

Every read goes through the DBH query language: ``search()`` and
``iterate()`` POST one query body to ``hentJSONTabellData``, ``get()``
sends an ``item`` clause on the id variable, and :meth:`download_csv`
streams the whole table from ``bulk-csv``. The API has no paging, no
totals, and no per-record routes, so ``count()`` and ``batch_get()`` are
disabled and every search answer carries the full result list.
"""

from collections.abc import AsyncIterator, Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, override

from pydantic import BaseModel

from bibliofabric import (
    ConfigurationError,
    NotFoundError,
    OnError,
    Resource,
    ValidationError,
    unsupported_operation,
)

from ..dialect import (
    HKDIR_BULK_CSV_PATH,
    HKDIR_DIALECT,
    HKDIR_QUERY_CSV_PATH,
    HKDIR_QUERY_JSON_PATH,
)
from ..filters import DbhFilter, DbhFilterSet
from ..table_csv import iter_query_csv

if TYPE_CHECKING:
    from httpx import Response


class HkdirResource[E: BaseModel](Resource[E]):
    """Base client for the kanalregister tables 850 to 853.

    ``batch_get()`` is disabled (``batch_size = 0``): the API has no route
    that reads several records by id, and ``batch_get`` would silently run
    an unfiltered match-all query.
    """

    dialect = HKDIR_DIALECT
    batch_size = 0
    search_method = "POST"
    count = unsupported_operation(
        "count",
        use="len(page.results) on search(); the DBH query routes report no totals",
    )

    tabell_id: ClassVar[int]
    """The DBH table number this resource reads, 850 to 853."""
    id_variabel: ClassVar[str]
    """The wire name of the id column ``get()`` filters on."""
    default_variabel: ClassVar[str] = "Original tittel"
    """The wire name of the variable the match-all default filter uses."""

    @override
    def _search_path(self, query: str | None) -> str:
        """Return the JSON query route; the query travels in the body."""
        del query
        return HKDIR_QUERY_JSON_PATH

    @override
    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, Any]:
        """Return the serialized DBH filter clauses.

        ``None`` sends a match-all clause on :attr:`default_variabel`; a
        :class:`DbhFilter` or :class:`DbhFilterSet` serializes as-is. A raw
        mapping is rejected: the DBH selection language has no field-value
        shortcut, so spell the clauses out.
        """
        match filters:
            case None:
                clauses = [
                    DbhFilter(
                        variabel=self.default_variabel, filter="all", values=["*"]
                    )
                ]
            case DbhFilter():
                clauses = [filters]
            case DbhFilterSet():
                clauses = list(filters.root)
            case _:
                raise ConfigurationError(
                    f"{type(self).__name__} takes DbhFilter, DbhFilterSet, or "
                    "None as filters; the DBH query language has no "
                    "field-to-value mapping form."
                )
        return {"filter": [clause.model_dump(mode="json") for clause in clauses]}

    @override
    def _build_search_body(self, query_params: Mapping[str, Any]) -> dict[str, Any]:
        """Return the DBH query body for the serialized filter clauses.

        ``variabler`` stays ``["*"]`` so every column of the table comes
        back; ``sortBy`` stays empty because the answers keep no stable
        order anyway. ``statuslinje`` is omitted, which keeps the delivery
        status record out of the answer.
        """
        return {
            "tabell_id": self.tabell_id,
            "api_versjon": 1,
            "variabler": ["*"],
            "sortBy": [],
            "filter": query_params.get("filter", []),
        }

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the value unchanged; table ids are bare numbers."""
        return value

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> E:
        """Return one record by its table id.

        The lookup runs an ``item`` clause on :attr:`id_variabel` through
        the JSON query route. Raises ``ConfigurationError`` when
        ``select=`` is passed (the tables have no field selection) or the
        id is blank, and ``NotFoundError`` when no record matches.
        """
        if select is not None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support select=: the DBH "
                "query routes have no field selection parameter."
            )
        value = str(id).strip()
        if not value:
            raise ConfigurationError(
                f"{type(self).__name__}.get requires a non-empty id."
            )
        page = await self.search(
            filters=DbhFilter(variabel=self.id_variabel, filter="item", values=[value]),
            params=params,
        )
        if not page.results:
            raise NotFoundError(f"No DBH record with {self.id_variabel} {id!r}.")
        return page.results[0]

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when the table id matches a record.

        Uses the query route; the API answers every ``HEAD`` for a whole
        table, so the default probe cannot work.
        """
        try:
            await self.get(id)
        except NotFoundError:
            return False
        return True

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
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> E | None:
        """Return the first matching record, or ``None`` when there is none.

        The DBH answers carry every match in one list, so the default
        ``page_size=1`` of the core method is dropped: the dialect has no
        page-size parameter and a passed ``page_size`` would raise.
        """
        return await super().first(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def download_csv(self, dest: Path | str) -> Path:
        """Stream the whole table from ``bulk-csv`` to ``dest``.

        The route answers every row of the table as comma-separated CSV:
        about 0.8 MB for table 850, 15 MB for 851, 2.7 MB for 852, and 36
        MB for 853. Read it with :func:`bibliofabric.hkdir.iter_table_csv`.
        The download goes to a temporary file next to ``dest`` that
        replaces ``dest`` only after the last chunk arrived, so an
        interrupted download leaves no partial file. Parent directories are
        created, an existing file is overwritten, and the path is returned.
        """
        return await self._client.download(
            f"{HKDIR_BULK_CSV_PATH}?rptNr={self.tabell_id}",
            dest,
            headers={"Accept": "text/csv, */*"},
        )

    async def search_csv(
        self,
        filters: DbhFilter | DbhFilterSet | None = None,
        *,
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[E]:
        """Run the query against ``hentCSVTabellData`` and yield records.

        The route answers the same rows as :meth:`search` in
        semicolon-separated CSV behind a ``#``-prefixed status preamble.
        Records stream out of the parsed response body; a row that fails
        validation raises :class:`bibliofabric.ValidationError`.
        """
        body = self._build_search_body(self._build_filter_params(filters))
        response: Response = await self._client.request(
            "POST",
            HKDIR_QUERY_CSV_PATH,
            json=body,
            headers={"Accept": "text/csv, */*"},
            params=params,
            retry=True,
        )
        for record in iter_query_csv(response.text, self.model):  # noqa: UP028 (sync twin is a plain generator, where `yield from` is valid)
            yield record


__all__ = ["HkdirResource"]

"""Client for the Zenodo records endpoint: search, versions, files, downloads."""

from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, override
from urllib.parse import quote

import httpx
from pydantic import BaseModel

from bibliofabric import OnError, attached_request, validate_model
from bibliofabric._async.resources import _check_on_error
from bibliofabric.exceptions import APIError, ConfigurationError, ValidationError
from bibliofabric.paging import Page

from ..dialect import RECORD_EXPORT_FORMATS, RECORD_SORT_OPTIONS
from ..ids import normalize_record_id
from ..models import ZenodoCommunity, ZenodoFiles, ZenodoRecord
from .resources import ZenodoResource


class RecordsResource(ZenodoResource[ZenodoRecord]):
    """Client for the ``/records`` endpoints.

    ``get`` accepts a version id (``24378467``) or a concept id
    (``6347574``); a concept id follows Zenodo's redirect and answers the
    newest version. ``versions`` and ``latest`` need a version id.
    """

    path = "records"
    model = ZenodoRecord
    batch_size = 0

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the bare numeric record id behind ``value``."""
        return normalize_record_id(value)

    @override
    def _search_params(
        self,
        *,
        filters: BaseModel | Mapping[str, Any] | None,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        params: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        """Build the query parameters and reject an unknown ``sort``.

        Zenodo answers a sort value outside :data:`RECORD_SORT_OPTIONS` with
        HTTP 400 deep in a harvest; the client raises before any request.
        """
        if sort is not None:
            wanted = sort if isinstance(sort, str) else ",".join(sort)
            if wanted not in RECORD_SORT_OPTIONS:
                raise ConfigurationError(
                    f"sort must be one of {sorted(RECORD_SORT_OPTIONS)}, "
                    f"got {wanted!r}."
                )
        return super()._search_params(
            filters=filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            params=params,
        )

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> ZenodoRecord:
        """Fetch one record by version or concept id.

        Zenodo answers a concept id with a redirect to the newest version;
        the redirect is followed. 404 raises :class:`NotFoundError`.
        """
        if select is not None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support field selection."
            )
        response = await self._client.request(
            "GET",
            self._item_path(id),
            params=dict(params) if params else None,
            follow_redirects=True,
        )
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise APIError(
                f"The record route answered {type(body).__name__} instead "
                "of a JSON object.",
                request=attached_request(response),
                response=response,
            )
        data = self._client._unwrapper.item(body)
        return self._validate(
            data, request=attached_request(response), response=response
        )

    @override
    async def search(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
        all_versions: bool = False,
    ) -> Page[ZenodoRecord]:
        """Fetch one page of records.

        ``query`` is an Elasticsearch query string (build clauses with
        :mod:`bibliofabric.zenodo.filters`). ``sort`` accepts ``bestmatch``,
        ``mostrecent``, and ``-mostrecent``; ``mostrecent`` puts the most
        recently updated records first and ``-mostrecent`` the oldest first,
        both by last update, not by publication date. ``all_versions`` counts
        every version of each matching concept, not only the newest.
        :attr:`Page.meta` carries the facet counts (``access_status``,
        ``file_type``, ``publication_date``, ``resource_type``,
        ``subject``).
        """
        return await super().search(
            filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=self._merge_params(params, all_versions=all_versions),
        )

    @override
    def iterate(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
        all_versions: bool = False,
    ) -> AsyncIterator[ZenodoRecord]:
        """Iterate over all matching records, page by page.

        Accepts the same arguments as :meth:`search`. Iteration stops at
        ``limit``, on an empty page, when ``hits.total`` records were seen,
        or when a page would cross the Elasticsearch ``max_result_window``
        of 10,000 results.
        """
        return super().iterate(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            limit=limit,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=self._merge_params(params, all_versions=all_versions),
        )

    @override
    async def collect(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
        all_versions: bool = False,
    ) -> list[ZenodoRecord]:
        """Collect ``iterate()`` output into a list, optionally bounded.

        Accepts ``all_versions`` like :meth:`search`.
        """
        return await super().collect(
            filters,
            limit=limit,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=self._merge_params(params, all_versions=all_versions),
        )

    @override
    async def first(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = 1,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
        all_versions: bool = False,
    ) -> ZenodoRecord | None:
        """Return the first matching record, or ``None`` when there is none.

        Accepts ``all_versions`` like :meth:`search`.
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
            params=self._merge_params(params, all_versions=all_versions),
        )

    @override
    async def count(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        params: Mapping[str, Any] | None = None,
        all_versions: bool = False,
    ) -> int:
        """Return ``hits.total`` of the query."""
        return await super().count(
            filters,
            query=query,
            params=self._merge_params(params, all_versions=all_versions),
        )

    async def versions(
        self,
        id: str | int,
        *,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[ZenodoRecord]:
        """List the versions of one concept, newest first.

        ``id`` is any version id of the concept (``24378467``); a concept
        id answers 404. Zenodo pages the list like a search (default
        ``size`` 25, sorted by ``version``) and reports the family size in
        ``hits.total``.
        """
        _check_on_error(on_error)
        query_params = self._search_params(
            filters=None, page=page, page_size=page_size, params=params
        )
        response = await self._client.request(
            "GET",
            f"{self.path.rstrip('/')}/{self._normalize_id(str(id))}/versions",
            params=query_params,
        )
        body = self._client._parse_body(response)
        unwrapper = self._client._unwrapper
        results = self._validate_records(
            unwrapper.results(body),
            on_error=on_error,
            failures=failures,
            request=attached_request(response),
            response=response,
        )
        effective_page = page if page is not None else self.dialect.page_start
        return Page(
            results=results,
            total=unwrapper.total(body),
            next_cursor=None,
            page=effective_page,
            meta=unwrapper.meta(body),
        )

    async def latest(self, id: str | int) -> ZenodoRecord:
        """Return the newest version of the concept ``id`` belongs to.

        ``id`` is any version id; Zenodo answers the ``versions/latest``
        route with a redirect to the newest version, which is followed.
        """
        response = await self._client.request(
            "GET",
            f"{self.path.rstrip('/')}/{self._normalize_id(str(id))}/versions/latest",
            follow_redirects=True,
        )
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise APIError(
                f"The record route answered {type(body).__name__} instead "
                "of a JSON object.",
                request=attached_request(response),
                response=response,
            )
        data = self._client._unwrapper.item(body)
        return self._validate(
            data, request=attached_request(response), response=response
        )

    async def files(self, id: str | int) -> ZenodoFiles:
        """List the files of one record version.

        Returns the full listing with one :class:`ZenodoFileEntry` per
        file; the file list embedded in a record is shorter.
        """
        response = await self._client.request(
            "GET", f"{self.path.rstrip('/')}/{self._normalize_id(str(id))}/files"
        )
        body = self._client._parse_body(response)
        return validate_model(
            ZenodoFiles,
            body,
            request=attached_request(response),
            response=response,
        )

    async def communities(
        self,
        id: str | int,
        *,
        page: int | None = None,
        page_size: int | None = None,
    ) -> Page[ZenodoCommunity]:
        """List the communities that include one record version.

        Zenodo pages the list like a search and reports the number of
        communities in ``hits.total``.
        """
        query_params = self._search_params(
            filters=None, page=page, page_size=page_size, params=None
        )
        response = await self._client.request(
            "GET",
            f"{self.path.rstrip('/')}/{self._normalize_id(str(id))}/communities",
            params=query_params,
        )
        body = self._client._parse_body(response)
        unwrapper = self._client._unwrapper
        request = attached_request(response)
        return Page(
            results=[
                validate_model(
                    ZenodoCommunity, entry, request=request, response=response
                )
                for entry in unwrapper.results(body)
            ],
            total=unwrapper.total(body),
            next_cursor=None,
            page=page if page is not None else self.dialect.page_start,
            meta=unwrapper.meta(body),
        )

    async def export(self, id: str | int, output_format: str) -> str:
        """Return one record version in an export format, as text.

        ``output_format`` is a name from
        :data:`bibliofabric.zenodo.RECORD_EXPORT_FORMATS`, such as
        ``bibtex``, ``csl``, ``datacite-json``, or ``dcat-ap``. The exports
        live on the website (``/records/{id}/export/{format}``), not under
        ``/api``.

        Raises:
            ConfigurationError: ``output_format`` is empty, carries a ``/``,
                or is not one of the names in ``RECORD_EXPORT_FORMATS``.
        """
        wanted = output_format.strip()
        if not wanted or "/" in wanted:
            raise ConfigurationError(
                f"{output_format!r} is not a Zenodo export format."
            )
        if wanted not in RECORD_EXPORT_FORMATS:
            raise ConfigurationError(
                f"{output_format!r} is not a Zenodo export format; use one of "
                f"{sorted(RECORD_EXPORT_FORMATS)}."
            )
        origin = httpx.URL(self._client.base_url).copy_with(path="/")
        url = origin.join(
            f"records/{self._normalize_id(str(id))}/export/{quote(wanted, safe='')}"
        )
        response = await self._client.request("GET", str(url))
        return response.text

    async def download_file(
        self,
        id: str | int,
        key: str,
        dest: Path | str,
    ) -> Path:
        """Stream one file of a record version to ``dest`` and return the path.

        ``key`` is the file name from the record's ``files`` list or from
        :meth:`files`. Creates parent directories and overwrites an
        existing file. The body goes to a temporary file next to ``dest``
        and replaces it only when complete, so an interrupted download
        leaves no partial file behind.
        """
        wanted = key.strip()
        if not wanted:
            raise ConfigurationError("key must be a non-empty file name.")
        url = (
            f"{self.path.rstrip('/')}/{self._normalize_id(str(id))}"
            f"/files/{quote(wanted, safe='')}/content"
        )
        return await self._client.download(url, dest)


__all__ = ["RecordsResource"]

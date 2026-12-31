"""Resource clients for the ClinicalTrials.gov studies and stats endpoints."""

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, override
from uuid import uuid4

from pydantic import BaseModel

from bibliofabric import BaseApiClient, Resource, validate_model
from bibliofabric.concurrency import run_in_thread
from bibliofabric.exceptions import ConfigurationError

from ..dialect import CTG_DIALECT, FIELD_STATS_TYPES, MAX_PAGE_SIZE, NCT_ID_PATTERN
from ..models import (
    EnumInfo,
    EnumInfoList,
    FieldNode,
    FieldNodeList,
    FieldValuesStats,
    FieldValuesStatsList,
    GzipStats,
    ListSizes,
    ListSizesList,
    SearchDocument,
    SearchDocumentList,
    Study,
)

_ID_PREFIXES = (
    "https://clinicaltrials.gov/study/",
    "http://clinicaltrials.gov/study/",
    "study/",
)


class StudiesResource(Resource[Study]):
    """Client for the ``/studies`` endpoints of ClinicalTrials.gov.

    ``search()``, ``iterate()``, ``count()``, ``collect()``, ``first()``,
    and ``batch_get()`` read ``GET /studies``; ``get()`` and ``exists()``
    read ``GET /studies/{nctId}``. ``metadata()``, ``search_areas()``, and
    ``enums()`` read the sibling metadata routes. ``query=`` maps to the
    ``query.term`` basic search area; the other ``query.*`` and
    ``filter.*`` parameters travel in :class:`StudyFilters`.
    """

    path = "studies"
    model = Study
    dialect = CTG_DIALECT
    batch_size = MAX_PAGE_SIZE
    #: Bytes of pipe-joined ``filter.ids`` one batch request may carry.
    _batch_query_cap = 6_000

    @override
    def _batch_chunk_cap(self) -> int:
        """Cap one chunk so ``filter.ids`` stays well under an 8 KB URL.

        NCT ids are 11 characters plus one pipe each, so 500 ids join to
        a query of about 6 KB.
        """
        return max(1, self._batch_query_cap // (len("NCT00000000") + 1))

    @override
    def _normalize_id(self, value: str) -> str:
        """Canonicalize an NCT id used in paths, batches, and dict keys.

        Accepts bare ids (``NCT00841061``, any letter case, leading zeros)
        and study URLs. Anything else raises, because ``GET /studies/{nctId}``
        would answer 400 for it.
        """
        text = value.strip()
        lowered = text.lower()
        for prefix in _ID_PREFIXES:
            if lowered.startswith(prefix):
                text = text[len(prefix) :].rstrip("/")
                break
        text = text.upper()
        if not NCT_ID_PATTERN.fullmatch(text):
            raise ConfigurationError(
                f"{value!r} is not an NCT id; ClinicalTrials.gov ids look "
                "like 'NCT00841061'."
            )
        return text

    @override
    def _default_params(self) -> dict[str, str]:
        # countTotal makes the first page carry totalCount, so search pages
        # and count() report totals; the API ignores it on later pages.
        return {"countTotal": "true"}

    @override
    def _record_keys(self, entity: Study, field: str) -> list[str]:
        del field  # the NCT id is the only record key
        protocol = entity.protocol_section
        identification = protocol.identification_module if protocol else None
        nct_id = identification.nct_id if identification else None
        if not nct_id:
            raise ConfigurationError(
                f"{type(self).__name__} cannot batch a Study that carries no "
                "protocolSection.identificationModule.nctId."
            )
        return [self._normalize_id(nct_id)]

    @override
    def _build_batch_params(self, field: str, values: Sequence[str]) -> dict[str, Any]:
        del field
        return {"filter.ids": "|".join(values)}

    async def metadata(
        self,
        *,
        include_indexed_only: bool = False,
        include_historic_only: bool = False,
    ) -> list["FieldNode"]:
        """Return the study data model fields.

        ``include_indexed_only`` adds fields that only answer searches, and
        ``include_historic_only`` adds fields that only historic records
        carry; both default to ``False`` upstream.
        """
        params: dict[str, str] = {}
        if include_indexed_only:
            params["includeIndexedOnly"] = "true"
        if include_historic_only:
            params["includeHistoricOnly"] = "true"
        response = await self._client.request(
            "GET", f"{self.path}/metadata", params=params or None
        )
        body = self._client._parse_body(response)
        result = validate_model(
            FieldNodeList, body, request=response.request, response=response
        )
        return list(result.root)

    async def search_areas(self) -> list[SearchDocument]:
        """Return the search documents and their search areas."""
        response = await self._client.request("GET", f"{self.path}/search-areas")
        body = self._client._parse_body(response)
        result = validate_model(
            SearchDocumentList, body, request=response.request, response=response
        )
        return list(result.root)

    async def enums(self) -> list[EnumInfo]:
        """Return the enumeration types of the data model and their values."""
        response = await self._client.request("GET", f"{self.path}/enums")
        body = self._client._parse_body(response)
        result = validate_model(
            EnumInfoList, body, request=response.request, response=response
        )
        return list(result.root)

    async def download_csv(
        self,
        dest: Path | str,
        *,
        filters: BaseModel | Mapping[str, Any] | None = None,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        page_size: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Path:
        """Download a search result as CSV, walking every page.

        ``GET /studies?format=csv`` answers ``text/csv`` whose first page
        starts with a header row and whose further pages carry an
        ``x-next-page-token`` header; the method fetches page after page and
        appends the rows until the header names no next token. With no
        filters or query that is the whole registry, hundreds of megabytes.
        ``fields`` does not apply: the CSV columns are a fixed set with
        human names (``NCT Number``, ``Study Title``, ...), not the JSON
        field names. Search-only options work: ``filters``, ``query``,
        ``sort``, and extra ``params`` (for example
        ``{"markupFormat": "legacy"}`` is ignored by the CSV columns but
        accepted upstream).

        Rows are written to a temporary file next to ``dest`` and moved into
        place after the last page, so an interrupted download leaves no
        partial file under the requested name.
        """
        target = Path(dest)
        query_params: dict[str, Any] = {"format": "csv"}
        if query is not None:
            query_params["query.term"] = query
        if sort is not None:
            query_params.update(self._format_sort(sort))
        if page_size is not None:
            if page_size < 1:
                raise ConfigurationError(
                    f"page_size must be at least 1, got {page_size}."
                )
            query_params["pageSize"] = min(page_size, MAX_PAGE_SIZE)
        query_params.update(self._build_filter_params(filters))
        if params is not None:
            query_params.update(params)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(f"{target.name}.{uuid4().hex}.part")
        token: str | None = None
        try:
            handle = await run_in_thread(temporary.open, "xb")
            try:
                while True:
                    page_params = dict(query_params)
                    if token is not None:
                        page_params["pageToken"] = token
                    # request() keeps the retry policy; stream() has none.
                    response = await self._client.request(
                        "GET",
                        self.path,
                        params=page_params,
                        headers={"Accept": "text/csv"},
                    )
                    await run_in_thread(handle.write, response.content)
                    token = response.headers.get("x-next-page-token")
                    if not token:
                        break
            finally:
                await run_in_thread(handle.close)
            await run_in_thread(temporary.replace, target)
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
        return target


class StatsResource:
    """Statistics endpoints of the ClinicalTrials.gov API."""

    def __init__(self, client: BaseApiClient) -> None:
        self._client = client

    async def sizes(self) -> GzipStats:
        """Return statistics of study JSON sizes."""
        response = await self._client.request("GET", "stats/size")
        body = self._client._parse_body(response)
        return validate_model(
            GzipStats, body, request=response.request, response=response
        )

    async def field_values(
        self,
        *,
        fields: Sequence[str] | None = None,
        types: Sequence[str] | None = None,
    ) -> list[FieldValuesStats]:
        """Return value statistics of leaf fields.

        ``fields`` selects fields by piece name or field path (for example
        ``"Phase"`` or
        ``"protocolSection.designModule.phases"``), ``types`` restricts the
        answer to field types out of ``ENUM``, ``STRING``, ``DATE``,
        ``INTEGER``, ``NUMBER``, and ``BOOLEAN``. Without arguments every
        field's statistics come back.
        """
        params: dict[str, Any] = {}
        if fields:
            params["fields"] = "|".join(fields)
        if types:
            unknown = sorted(set(types) - FIELD_STATS_TYPES)
            if unknown:
                raise ConfigurationError(
                    f"types must be drawn from {sorted(FIELD_STATS_TYPES)}, "
                    f"got unknown {unknown}."
                )
            params["types"] = "|".join(types)
        response = await self._client.request(
            "GET", "stats/field/values", params=params or None
        )
        body = self._client._parse_body(response)
        result = validate_model(
            FieldValuesStatsList, body, request=response.request, response=response
        )
        return list(result.root)

    async def field_sizes(
        self, *, fields: Sequence[str] | None = None
    ) -> list[ListSizes]:
        """Return size statistics of list fields.

        ``fields`` selects fields by piece name or field path; without it
        every list field's statistics come back.
        """
        params: dict[str, Any] = {}
        if fields:
            params["fields"] = "|".join(fields)
        response = await self._client.request(
            "GET", "stats/field/sizes", params=params or None
        )
        body = self._client._parse_body(response)
        result = validate_model(
            ListSizesList, body, request=response.request, response=response
        )
        return list(result.root)


__all__ = ["StatsResource", "StudiesResource"]

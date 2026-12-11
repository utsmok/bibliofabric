"""Client for the Dataverse dataset endpoints."""

from collections.abc import Mapping, Sequence
from typing import Any, override
from urllib.parse import quote

from bibliofabric import (
    OnError,
    attached_request,
    unsupported_operation,
    validate_model,
)
from bibliofabric._async.resources import _check_on_error
from bibliofabric.exceptions import (
    APIError,
    ConfigurationError,
    NotFoundError,
    ValidationError,
)
from bibliofabric.paging import Page

from ..dialect import (
    DATAVERSE_LIMIT_OFFSET_DIALECT,
    FILE_ACCESS_STATUSES,
    FILE_ORDER_CRITERIA,
    validate_exporter,
)
from ..ids import (
    is_persistent_id,
    normalize_dataset_id,
    normalize_dataset_version,
    normalize_persistent_id,
)
from ..models import Dataset, DatasetVersion, FileMetadata, MetadataBlocks
from .resources import DataverseResource, identifier_route


class _VersionListings(DataverseResource[DatasetVersion]):
    """Resource view of the versions of one dataset; path is bound per id."""

    path = "datasets"
    model = DatasetVersion
    batch_size = 0
    dialect = DATAVERSE_LIMIT_OFFSET_DIALECT


class _VersionFiles(DataverseResource[FileMetadata]):
    """Resource view of the files of one dataset version."""

    path = "datasets"
    model = FileMetadata
    batch_size = 0
    dialect = DATAVERSE_LIMIT_OFFSET_DIALECT


def _dataset_segment(value: str | int) -> tuple[str, dict[str, str]]:
    """Return the route segment for a dataset id or persistent id.

    The persistent-id split comes from ``identifier_route``; the plain
    branch still validates the numeric id.
    """
    segment, query = identifier_route(value)
    return (segment if query else normalize_dataset_id(segment)), query


class DatasetsResource(DataverseResource[Dataset]):
    """Client for the ``/datasets`` endpoints.

    Every method accepts the numeric database id (``46625``) or the
    persistent id (``doi:10.7910/DVN/27221``, or its ``doi.org`` URL).
    The version arguments accept a number (``1.0``) or the specifiers
    ``:latest``, ``:latest-published``, and ``:draft``; the draft needs a
    token with access.
    """

    path = "datasets"
    model = Dataset
    batch_size = 0

    search = unsupported_operation("search", use="client.search.search()")
    iterate = unsupported_operation("iterate", use="client.search.iterate()")
    collect = unsupported_operation("collect", use="client.search.collect()")
    first = unsupported_operation("first", use="client.search.first()")
    count = unsupported_operation("count", use="client.search.count()")

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the bare numeric dataset id behind ``value``."""
        return normalize_dataset_id(value)

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when the dataset exists, ``False`` on 404."""
        segment, query = _dataset_segment(id)
        try:
            await self._client.request(
                "GET", f"datasets/{segment}", params=query or None
            )
        except NotFoundError:
            return False
        return True

    def _version_path(self, value: str | int, version: str | None) -> str:
        """Return the ``datasets/{id}/versions/{v}`` route for ``value``."""
        segment, _ = _dataset_segment(value)
        wanted = normalize_dataset_version(version) if version else ":latest"
        return f"datasets/{segment}/versions/{quote(wanted, safe=':0123456789.')}"

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
        return_owners: bool | None = None,
    ) -> Dataset:
        """Fetch one dataset with its latest visible version.

        Without a token this is the newest published version; with a
        token that has access, the draft. ``return_owners`` includes the
        collections the dataset is part of.

        Raises:
            ConfigurationError: ``select`` is passed; the route has no
                field selection.
        """
        if select is not None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support field selection."
            )
        segment, query = _dataset_segment(id)
        merged: dict[str, Any] = {**query, **(dict(params) if params else {})}
        if return_owners is not None:
            merged["returnOwners"] = "true" if return_owners else "false"
        response = await self._client.request(
            "GET", f"datasets/{segment}", params=merged or None
        )
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise APIError(
                f"The dataset route answered {type(body).__name__} instead "
                "of a JSON object.",
                request=attached_request(response),
                response=response,
            )
        data = self._client._unwrapper.item(body)
        return self._validate(
            data, request=attached_request(response), response=response
        )

    async def version(
        self,
        id: str | int,
        version: str = ":latest",
        *,
        exclude_files: bool | None = None,
        exclude_metadata_blocks: bool | None = None,
        include_deaccessioned: bool | None = None,
        return_owners: bool | None = None,
    ) -> DatasetVersion:
        """Fetch one version of a dataset.

        ``:latest`` prefers the draft over the newest published version;
        ``:latest-published`` never answers the draft. ``exclude_files``
        (default ``true`` upstream) drops the file list and
        ``exclude_metadata_blocks`` (default ``false``) drops the typed
        metadata blocks.
        """
        segment, query = _dataset_segment(id)
        merged: dict[str, Any] = {
            **query,
            **self._flag_value("excludeFiles", value=exclude_files),
            **self._flag_value("excludeMetadataBlocks", value=exclude_metadata_blocks),
            **self._flag_value("includeDeaccessioned", value=include_deaccessioned),
            **self._flag_value("returnOwners", value=return_owners),
        }
        response = await self._client.request(
            "GET", self._version_path(id, version), params=merged or None
        )
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise APIError(
                f"The dataset version route answered {type(body).__name__} "
                "instead of a JSON object.",
                request=attached_request(response),
                response=response,
            )
        data = self._client._unwrapper.item(body)
        return validate_model(
            DatasetVersion,
            data,
            request=attached_request(response),
            response=response,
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
    ) -> Page[DatasetVersion]:
        """List the versions of one dataset, newest first.

        The route pages with ``limit`` and ``offset``; ``page`` is the
        zero-based offset index and ``page_size`` maps to ``limit``. The
        answer carries no total, so :attr:`Page.total` is ``None``.
        """
        _check_on_error(on_error)
        segment, query = _dataset_segment(id)
        scoped = _VersionListings(
            self._client,
            path=f"datasets/{segment}/versions",
            dialect=DATAVERSE_LIMIT_OFFSET_DIALECT,
        )
        merged: dict[str, Any] = {**query, **(dict(params) if params else {})}
        return await scoped.search(
            None,
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=merged or None,
        )

    _FILE_FILTER_KEYS = frozenset(
        {
            "contentType",
            "categoryName",
            "tabularTagName",
            "searchText",
            "accessStatus",
            "orderCriteria",
            "includeDeaccessioned",
        }
    )

    async def files(
        self,
        id: str | int,
        version: str = ":latest",
        filters: Mapping[str, Any] | None = None,
        *,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[FileMetadata]:
        """List the files of one dataset version, paged.

        The route pages with ``limit`` and ``offset``; ``page`` is the
        zero-based offset index and ``page_size`` maps to ``limit``.
        ``filters`` takes the route's filter parameters as a mapping:
        ``contentType``, ``categoryName``, ``tabularTagName``,
        ``searchText``, ``accessStatus`` (``Public``, ``Restricted``,
        ``EmbargoedThenRestricted``, ``EmbargoedThenPublic``,
        ``RetentionPeriodExpired``), ``orderCriteria`` (``NameAZ``
        default, ``NameZA``, ``Newest``, ``Oldest``, ``Size``, ``Type``;
        the values are case sensitive upstream), and
        ``includeDeaccessioned``.

        Raises:
            ConfigurationError: ``filters`` carries an unknown key or a
                value outside the lists above.
        """
        _check_on_error(on_error)
        route_filters = dict(filters) if filters else {}
        unknown = sorted(set(route_filters) - self._FILE_FILTER_KEYS)
        if unknown:
            raise ConfigurationError(
                f"files() filters accept {sorted(self._FILE_FILTER_KEYS)}, "
                f"got {unknown[0]!r}."
            )
        criteria = route_filters.get("orderCriteria")
        if criteria is not None and criteria not in FILE_ORDER_CRITERIA:
            raise ConfigurationError(
                f"order_criteria must be one of {sorted(FILE_ORDER_CRITERIA)}, "
                f"got {criteria!r}."
            )
        status = route_filters.get("accessStatus")
        if status is not None and status not in FILE_ACCESS_STATUSES:
            raise ConfigurationError(
                f"access_status must be one of {sorted(FILE_ACCESS_STATUSES)}, "
                f"got {status!r}."
            )
        deaccessioned = route_filters.get("includeDeaccessioned")
        if deaccessioned is not None:
            route_filters["includeDeaccessioned"] = "true" if deaccessioned else "false"
        segment, query = _dataset_segment(id)
        wanted = normalize_dataset_version(version)
        scoped = _VersionFiles(
            self._client,
            path=f"datasets/{segment}/versions/{quote(wanted, safe=':0123456789.')}/files",
            dialect=DATAVERSE_LIMIT_OFFSET_DIALECT,
        )
        merged: dict[str, Any] = {
            **query,
            **route_filters,
            **(dict(params) if params else {}),
        }
        return await scoped.search(
            None,
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=merged or None,
        )

    async def metadata(self, id: str | int, version: str = ":latest") -> MetadataBlocks:
        """Return the metadata blocks of one dataset version.

        The answer maps block names (``citation``, ``geospatial``, ...)
        to their typed fields, without files or other version members.
        """
        segment, query = _dataset_segment(id)
        wanted = normalize_dataset_version(version)
        response = await self._client.request(
            "GET",
            f"datasets/{segment}/versions/{quote(wanted, safe=':0123456789.')}/metadata",
            params=query or None,
        )
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise APIError(
                f"The metadata route answered {type(body).__name__} instead "
                "of a JSON object.",
                request=attached_request(response),
                response=response,
            )
        data = self._client._unwrapper.item(body)
        return validate_model(
            MetadataBlocks,
            data,
            request=attached_request(response),
            response=response,
        )

    async def export(
        self,
        id: str | int,
        exporter: str,
        version: str | None = None,
    ) -> str:
        """Return the metadata of a dataset in an export format, as text.

        ``exporter`` is a name such as ``dataverse_json``, ``Datacite``,
        ``dcterms``, ``ddi``, or ``oai_dc``; the exporters vary per
        installation, and ``client.info.export_formats()`` answers the
        names of the installation this client points at. Without
        ``version`` the route answers the latest published version;
        ``:draft`` needs a token with access.

        Raises:
            ConfigurationError: ``id`` is a numeric database id (the
                route takes a persistent id only), or ``exporter`` or
                ``version`` is malformed.
        """
        wanted = validate_exporter(exporter)
        text = str(id).strip()
        if not is_persistent_id(text):
            raise ConfigurationError(
                "export() takes a dataset persistent id (doi:... or "
                "hdl:...), not a numeric id."
            )
        query: dict[str, str] = {
            "exporter": wanted,
            "persistentId": normalize_persistent_id(text),
        }
        if version is not None:
            query["version"] = normalize_dataset_version(version)
        response = await self._client.request("GET", "datasets/export", params=query)
        return response.text

    @staticmethod
    def _flag_value(key: str, *, value: bool | None) -> dict[str, str]:
        """Return ``{key: "true"|"false"}`` for a switch, or nothing."""
        if value is None:
            return {}
        return {key: "true" if value else "false"}


__all__ = ["DatasetsResource"]

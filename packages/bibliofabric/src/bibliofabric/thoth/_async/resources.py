"""Async resource clients for Thoth GraphQL queries."""

from typing import Any

from bibliofabric import BaseApiClient, NotFoundError, validate_model
from bibliofabric.exceptions import APIError, ConfigurationError

from ..dialect import THOTH_GRAPHQL_PATH
from ..models import ThothPublisher, ThothWork

_WORK_FIELDS = """
workId
fullTitle
doi
publicationDate
workStatus
workType
license
imprint {
  imprintName
  publisher {
    publisherId
    publisherName
  }
}
publications {
  publicationId
  publicationType
  isbn
}
contributions {
  fullName
  contributionType
}
""".strip()

_PUBLISHER_FIELDS = """
publisherId
publisherName
publisherShortname
publisherUrl
""".strip()


async def _gql(
    client: BaseApiClient, query: str, variables: dict[str, Any] | None = None
) -> dict[str, Any]:
    payload: dict[str, Any] = {"query": query}
    if variables:
        payload["variables"] = variables
    response = await client.request("POST", THOTH_GRAPHQL_PATH, json=payload)
    body = client._parse_body(response)
    if not isinstance(body, dict):
        raise APIError(
            f"Thoth GraphQL answered {type(body).__name__} instead of a JSON object.",
            request=response.request,
            response=response,
        )
    errors = body.get("errors")
    if errors:
        for error in errors:
            message = (
                str(error.get("message", "")) if isinstance(error, dict) else str(error)
            )
            if "no record was found" in message.lower():
                raise NotFoundError(
                    f"Thoth record not found: {message}",
                    body=body,
                    request=response.request,
                    response=response,
                )
        raise APIError(
            f"Thoth GraphQL error: {errors}",
            body=body,
            request=response.request,
            response=response,
        )
    data = body.get("data")
    return data if isinstance(data, dict) else {}


def _normalize_doi(doi: str) -> str:
    cleaned = doi.strip()
    for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
        if cleaned.lower().startswith(prefix):
            return f"https://doi.org/{cleaned[len(prefix) :].strip()}"
    return f"https://doi.org/{cleaned}" if cleaned else ""


class _BaseWorksResource:
    _list_field: str
    _by_doi_field: str
    _count_field: str

    def __init__(self, client: BaseApiClient) -> None:
        self._client = client

    async def search(
        self,
        *,
        filter: str | None = None,
        limit: int = 25,
        offset: int = 0,
        license_is_open: bool | None = None,
    ) -> list[ThothWork]:
        """Search records with optional text ``filter``, paging, and OA filter."""
        query = (
            f"query($limit: Int, $offset: Int, $filter: String, $licenseIsOpen: Boolean) {{"
            f" {self._list_field}(limit: $limit, offset: $offset, filter: $filter,"
            f" licenseIsOpen: $licenseIsOpen) {{ {_WORK_FIELDS} }} }}"
        )
        variables: dict[str, Any] = {"limit": limit, "offset": offset}
        if filter is not None:
            variables["filter"] = filter
        if license_is_open is not None:
            variables["licenseIsOpen"] = license_is_open
        data = await _gql(self._client, query, variables)
        rows = data.get(self._list_field) or []
        return [validate_model(ThothWork, row) for row in rows]

    async def count(
        self,
        *,
        filter: str | None = None,
        license_is_open: bool | None = None,
    ) -> int:
        """Return total matching record count."""
        query = (
            f"query($filter: String, $licenseIsOpen: Boolean) {{"
            f" {self._count_field}(filter: $filter, licenseIsOpen: $licenseIsOpen) }}"
        )
        variables: dict[str, Any] = {}
        if filter is not None:
            variables["filter"] = filter
        if license_is_open is not None:
            variables["licenseIsOpen"] = license_is_open
        data = await _gql(self._client, query, variables)
        value = data.get(self._count_field)
        return int(value) if isinstance(value, int) else 0

    async def get_by_doi(self, doi: str) -> ThothWork:
        """Fetch one work/book by DOI.

        A missing DOI raises ``NotFoundError``: the live API answers the
        GraphQL error ``No record was found`` for an unknown DOI, and the
        client maps it to ``NotFoundError``; a null answer without errors
        does the same.
        """
        canonical = _normalize_doi(doi)
        if not canonical:
            raise ConfigurationError("doi must be a non-empty string.")
        query = f"query($doi: Doi!) {{ {self._by_doi_field}(doi: $doi) {{ {_WORK_FIELDS} }} }}"
        data = await _gql(self._client, query, {"doi": canonical})
        item = data.get(self._by_doi_field)
        if item is None:
            raise NotFoundError(f"Thoth record not found for DOI {canonical}.")
        return validate_model(ThothWork, item)


class WorksResource(_BaseWorksResource):
    """Queries over all Thoth works."""

    _list_field = "works"
    _by_doi_field = "workByDoi"
    _count_field = "workCount"

    async def get(self, work_id: str) -> ThothWork:
        """Fetch one work by Thoth UUID."""
        cleaned = work_id.strip()
        if not cleaned:
            raise ConfigurationError("work_id must be a non-empty UUID.")
        query = f"query($id: Uuid!) {{ work(workId: $id) {{ {_WORK_FIELDS} }} }}"
        data = await _gql(self._client, query, {"id": cleaned})
        item = data.get("work")
        if item is None:
            raise NotFoundError(f"Thoth work {cleaned} not found.")
        return validate_model(ThothWork, item)


class BooksResource(_BaseWorksResource):
    """Queries over Thoth books."""

    _list_field = "books"
    _by_doi_field = "bookByDoi"
    _count_field = "bookCount"


class PublishersResource:
    """Queries over Thoth publishers."""

    def __init__(self, client: BaseApiClient) -> None:
        self._client = client

    async def search(
        self,
        *,
        filter: str | None = None,
        limit: int = 25,
        offset: int = 0,
    ) -> list[ThothPublisher]:
        """List publishers with optional text filter and paging."""
        query = (
            "query($limit: Int, $offset: Int, $filter: String) {"
            f" publishers(limit: $limit, offset: $offset, filter: $filter)"
            f" {{ {_PUBLISHER_FIELDS} }} }}"
        )
        variables: dict[str, Any] = {"limit": limit, "offset": offset}
        if filter is not None:
            variables["filter"] = filter
        data = await _gql(self._client, query, variables)
        rows = data.get("publishers") or []
        return [validate_model(ThothPublisher, row) for row in rows]

    async def get(self, publisher_id: str) -> ThothPublisher:
        """Fetch one publisher by Thoth UUID."""
        cleaned = publisher_id.strip()
        if not cleaned:
            raise ConfigurationError("publisher_id must be a non-empty UUID.")
        query = (
            f"query($id: Uuid!) {{ publisher(publisherId: $id)"
            f" {{ {_PUBLISHER_FIELDS} }} }}"
        )
        data = await _gql(self._client, query, {"id": cleaned})
        item = data.get("publisher")
        if item is None:
            raise NotFoundError(f"Thoth publisher {cleaned} not found.")
        return validate_model(ThothPublisher, item)

    async def count(self, *, filter: str | None = None) -> int:
        """Return total matching publisher count."""
        query = "query($filter: String) { publisherCount(filter: $filter) }"
        variables: dict[str, Any] = {"filter": filter} if filter is not None else {}
        data = await _gql(self._client, query, variables)
        value = data.get("publisherCount")
        return int(value) if isinstance(value, int) else 0


__all__ = ["BooksResource", "PublishersResource", "WorksResource", "_gql"]

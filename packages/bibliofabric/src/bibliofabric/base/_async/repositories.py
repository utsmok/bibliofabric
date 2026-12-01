"""The repository resource: ``ListRepositories`` and ``ListProfile``."""

from collections.abc import Mapping
from typing import Any

from bibliofabric import BaseApiClient, attached_request, decode_xml, validate_model
from bibliofabric.exceptions import ConfigurationError

from ..dialect import BASE_SEARCH_PATH
from ..models.document import Repository, RepositoryProfile
from ..solr import parse_repository_list, parse_repository_profile


class RepositoriesResource:
    """The repository routes of the interface.

    ``list()`` reads ``func=ListRepositories``, which answers one unpaged
    XML list; an optional ``coll`` scopes it to a pre-defined collection
    (for example ``ceu`` for Europe or ``denw`` for North Rhine-Westphalia).
    ``profile()`` reads ``func=ListProfile`` for one repository, named by
    the ``internal_name`` a list entry carries.
    """

    def __init__(self, client: BaseApiClient) -> None:
        """Build the directory client over an owning :class:`BaseClient`."""
        self._client = client

    async def list(
        self,
        *,
        coll: str | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> list[Repository]:
        """Return the repositories of BASE, or of one collection."""
        query_params: dict[str, Any] = {"func": "ListRepositories", **(params or {})}
        if coll is not None:
            query_params["coll"] = coll
        response = await self._client.request(
            "GET", BASE_SEARCH_PATH, params=query_params
        )
        data = parse_repository_list(decode_xml(response))
        return [
            validate_model(
                Repository,
                record,
                request=attached_request(response),
                response=response,
            )
            for record in data["repositories"]
        ]

    async def profile(
        self,
        target: str,
        *,
        params: Mapping[str, Any] | None = None,
    ) -> RepositoryProfile:
        """Return the profile of one repository, named by internal name."""
        cleaned = target.strip()
        if not cleaned:
            raise ConfigurationError("profile() requires a non-empty target name.")
        query_params: dict[str, Any] = {
            "func": "ListProfile",
            "target": cleaned,
            **(params or {}),
        }
        response = await self._client.request(
            "GET", BASE_SEARCH_PATH, params=query_params
        )
        data = parse_repository_profile(decode_xml(response))
        return validate_model(
            RepositoryProfile,
            data,
            request=attached_request(response),
            response=response,
        )


__all__ = ["RepositoriesResource"]

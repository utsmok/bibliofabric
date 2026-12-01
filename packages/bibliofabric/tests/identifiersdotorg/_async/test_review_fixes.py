"""Regression tests for identifiersdotorg review fixes."""

import pytest

from bibliofabric import APIError, NotFoundError
from bibliofabric.identifiersdotorg import (
    IdentifiersDotOrgClient,
    IdentifiersDotOrgSettings,
)


def _client() -> IdentifiersDotOrgClient:
    return IdentifiersDotOrgClient(
        settings=IdentifiersDotOrgSettings(
            _env_file=None, max_requests_per_second=None, max_retries=0
        )
    )


async def test_resolve_maps_400_to_not_found_but_preserves_500(httpx_mock) -> None:
    httpx_mock.add_response(status_code=400, json={"errorMessage": "Unknown prefix"})
    httpx_mock.add_response(status_code=500, json={"errorMessage": "Internal error"})
    async with _client() as client:
        with pytest.raises(NotFoundError):
            await client.resolve("unknown:1")
        with pytest.raises(APIError) as exc_info:
            await client.resolve("taxonomy:9606")
        assert not isinstance(exc_info.value, NotFoundError)


async def test_reverse_and_namespace_usage_guard_non_dict(httpx_mock) -> None:
    httpx_mock.add_response(json=["not", "a", "dict"])
    httpx_mock.add_response(json=["not", "a", "dict"])
    async with _client() as client:
        with pytest.raises(APIError):
            await client.reverse("https://example.org/1")
        with pytest.raises(APIError):
            await client.namespace_usage("taxonomy")

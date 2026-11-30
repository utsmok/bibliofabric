"""Error mapping: 404, 401, and malformed payloads."""

import pytest

from bibliofabric import APIError, AuthError, NotFoundError, ValidationError


async def test_unknown_id_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(
        status_code=404,
        json={"detail": "Work not found"},
    )
    with pytest.raises(NotFoundError):
        await client.works.get("1")


async def test_missing_key_raises_auth_error(keyless_client, httpx_mock):
    httpx_mock.add_response(
        status_code=401,
        json={"detail": "Unauthorized"},
    )
    with pytest.raises(AuthError):
        await keyless_client.works.get("8848131")


async def test_bad_key_raises_auth_error(client, httpx_mock):
    httpx_mock.add_response(
        status_code=401,
        json={"detail": "Unauthorized"},
    )
    with pytest.raises(AuthError):
        await client.works.get("8848131")


async def test_bad_record_raises_validation_error_with_raw(client, httpx_mock):
    httpx_mock.add_response(
        json={
            "totalHits": 1,
            "limit": 1,
            "offset": 0,
            "results": [{"id": "not-an-integer", "yearPublished": []}],
        }
    )
    with pytest.raises(ValidationError) as excinfo:
        await client.works.search(query="x")
    assert excinfo.value.raw is not None


async def test_upstream_400_surfaces_as_api_error(client, httpx_mock):
    httpx_mock.add_response(
        status_code=400,
        json={"detail": "Invalid query"},
    )
    with pytest.raises(APIError):
        await client.works.search(query="broken(")

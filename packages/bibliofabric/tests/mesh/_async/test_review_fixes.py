"""Regression tests for mesh review fixes."""

import pytest

from bibliofabric import ConfigurationError, ValidationError
from bibliofabric.mesh import MeshClient, MeshSettings, normalize_mesh_id


def _client() -> MeshClient:
    return MeshClient(
        settings=MeshSettings(_env_file=None, max_requests_per_second=None)
    )


async def test_lookup_unsupported_operations() -> None:
    async with _client() as client:
        for method in ("get", "exists", "iterate", "collect", "first", "count"):
            with pytest.raises(ConfigurationError):
                fn = getattr(client.lookup, method)
                if method in ("get", "exists"):
                    await fn("D000001")
                elif method == "iterate":
                    async for _ in fn():
                        pass
                else:
                    await fn()


async def test_records_unsupported_operations_and_foreign_json(httpx_mock) -> None:
    httpx_mock.add_response(json={"error": "bad"})
    async with _client() as client:
        for method in ("search", "collect", "first", "count"):
            with pytest.raises(ConfigurationError):
                await getattr(client.records, method)()
        with pytest.raises(ValidationError):
            await client.records.get("D000001")


def test_normalize_mesh_id_rejects_path_and_query_chars() -> None:
    for bad in (
        "D000001/extra",
        "D000001?a=1",
        "D000001#frag",
        "http://id.nlm.nih.gov/mesh/D000001?x=1",
    ):
        with pytest.raises(ConfigurationError):
            normalize_mesh_id(bad)

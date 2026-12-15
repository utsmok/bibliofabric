"""Constructor wiring of the ``cache`` keyword on a concrete client."""

from bibliofabric.cache import MemoryCache
from bibliofabric.mesh import MeshClient, MeshSettings

from ..conftest import hit


def _settings() -> MeshSettings:
    """Fast, deterministic settings that never read the environment."""
    return MeshSettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        cache_enabled=False,
        rate_limits={},
        user_agent=None,
        mailto=None,
    )


async def test_a_passed_cache_stays_caller_owned_and_answers_reads(httpx_mock):
    httpx_mock.add_response(json=[hit("D000001", "Calcimycin")])
    cache = MemoryCache()
    client = MeshClient(settings=_settings(), cache=cache)
    try:
        first = await client.lookup.descriptors("Calcimycin")
        second = await client.lookup.descriptors("Calcimycin")
    finally:
        await client.aclose()
    assert len(httpx_mock.get_requests()) == 1
    assert first == second
    assert client._cache is cache

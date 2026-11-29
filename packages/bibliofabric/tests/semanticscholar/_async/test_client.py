"""Client wiring: constructor shortcuts and credential headers."""

from bibliofabric.semanticscholar import (
    SemanticScholarClient,
    SemanticScholarSettings,
)

from ..conftest import load_fixture

PAPER = load_fixture("paper.json")


def settings_with(
    api_key: str | None = None, mailto: str | None = None
) -> SemanticScholarSettings:
    """Build explicit, fast, deterministic settings for one test."""
    return SemanticScholarSettings(
        _env_file=None,
        api_key=api_key,
        mailto=mailto,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )


async def test_settings_api_key_is_sent(httpx_mock):
    httpx_mock.add_response(json=PAPER)
    async with SemanticScholarClient(
        settings=settings_with(api_key="from-settings")
    ) as client:
        await client.papers.get("ARXIV:2106.15928")
    assert httpx_mock.get_requests()[0].headers["x-api-key"] == "from-settings"


async def test_api_key_shortcut_overrides_settings(httpx_mock):
    httpx_mock.add_response(json=PAPER)
    async with SemanticScholarClient(
        settings=settings_with(api_key="from-settings"), api_key="from-kwarg"
    ) as client:
        await client.papers.get("ARXIV:2106.15928")
    assert httpx_mock.get_requests()[0].headers["x-api-key"] == "from-kwarg"


async def test_blank_api_key_shortcut_forces_keyless(httpx_mock):
    httpx_mock.add_response(json=PAPER)
    async with SemanticScholarClient(
        settings=settings_with(api_key="from-settings"), api_key="  "
    ) as client:
        await client.papers.get("ARXIV:2106.15928")
    assert "x-api-key" not in httpx_mock.get_requests()[0].headers


async def test_mailto_sets_user_agent(httpx_mock):
    httpx_mock.add_response(json=PAPER)
    async with SemanticScholarClient(
        settings=settings_with(), mailto="x@example.org"
    ) as client:
        await client.papers.get("ARXIV:2106.15928")
    agent = httpx_mock.get_requests()[0].headers["user-agent"]
    assert "mailto:x@example.org" in agent

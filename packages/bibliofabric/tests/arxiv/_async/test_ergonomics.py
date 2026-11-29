"""Ergonomics regression tests: constructor shortcut and id forms."""

from bibliofabric.arxiv import ArxivClient, ArxivSettings

from ..conftest import entry, feed


def user_agent(request) -> str:
    return request.headers["user-agent"]


async def test_mailto_reaches_the_user_agent(settings, httpx_mock):
    async with ArxivClient(settings=settings, mailto="x@example.org") as client:
        httpx_mock.add_response(text=feed(entries=entry("1706.03762v7"), total=1))
        await client.query.get("1706.03762")
        request = httpx_mock.get_requests()[-1]
        assert "x@example.org" in user_agent(request)


async def test_mailto_overrides_the_settings_value(httpx_mock):
    settings = ArxivSettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
        mailto="settings@example.org",
    )
    async with ArxivClient(settings=settings, mailto="x@example.org") as client:
        httpx_mock.add_response(text=feed(entries=entry("1706.03762v7"), total=1))
        await client.query.get("1706.03762")
        request = httpx_mock.get_requests()[-1]
        assert "x@example.org" in user_agent(request)
        assert "settings@example.org" not in user_agent(request)

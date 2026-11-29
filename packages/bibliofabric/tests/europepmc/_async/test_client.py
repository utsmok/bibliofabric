"""Client-level behaviour: constructor shortcuts and default headers."""

from bibliofabric.europepmc import EuropePmcClient

from ..conftest import search_envelope


async def test_mailto_reaches_the_user_agent(httpx_mock, settings):
    httpx_mock.add_response(json=search_envelope([], hit_count=7))

    async with EuropePmcClient(settings=settings, mailto="x@example.org") as client:
        assert await client.articles.count(query="cancer") == 7

    request = httpx_mock.get_requests()[0]
    assert "x@example.org" in request.headers["user-agent"]


async def test_explicit_mailto_overrides_the_settings_value(httpx_mock, settings):
    httpx_mock.add_response(json=search_envelope([], hit_count=7))
    from_settings = settings.model_copy(update={"mailto": "settings@example.org"})

    async with EuropePmcClient(
        settings=from_settings, mailto="kw@example.org"
    ) as client:
        await client.articles.count(query="cancer")

    request = httpx_mock.get_requests()[0]
    assert "kw@example.org" in request.headers["user-agent"]
    assert "settings@example.org" not in request.headers["user-agent"]

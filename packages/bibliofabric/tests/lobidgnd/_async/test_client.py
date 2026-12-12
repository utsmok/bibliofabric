"""Client-level behaviour: default headers and the mailto User-Agent."""

from bibliofabric.lobidgnd import LobidGndClient

from ..conftest import search_envelope


async def test_mailto_reaches_the_user_agent(httpx_mock, settings):
    httpx_mock.add_response(json=search_envelope([]))

    async with LobidGndClient(settings=settings, mailto="gnd@example.org") as client:
        await client.authorities.count(query="*")

    request = httpx_mock.get_requests()[0]
    assert "gnd@example.org" in request.headers["user-agent"]


async def test_json_accept_header_on_every_route(httpx_mock, settings):
    httpx_mock.add_response(json={})
    httpx_mock.add_response(json={"member": []})

    async with LobidGndClient(settings=settings) as client:
        await client.reconcile.manifest()
        await client.authorities.search(query="x", page_size=1)

    requests = httpx_mock.get_requests()
    assert all(r.headers["accept"] == "application/json" for r in requests)

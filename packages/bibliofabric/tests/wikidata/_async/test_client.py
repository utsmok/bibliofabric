"""Client-level behaviour: constructor shortcuts and default headers."""

from bibliofabric.wikidata import WikidataClient

from ..conftest import entities_envelope, entity


async def test_mailto_reaches_the_user_agent(httpx_mock, settings):
    httpx_mock.add_response(json=entities_envelope(entity()))
    # ``user_agent`` set replaces the whole header, mailto included.
    quiet = settings.model_copy(update={"user_agent": None})

    async with WikidataClient(settings=quiet, mailto="x@example.org") as client:
        await client.entities.get("Q42")

    request = httpx_mock.get_requests()[0]
    assert "x@example.org" in request.headers["user-agent"]


async def test_explicit_mailto_overrides_the_settings_value(httpx_mock, settings):
    httpx_mock.add_response(json=entities_envelope(entity()))
    quiet = settings.model_copy(
        update={"user_agent": None, "mailto": "settings@example.org"}
    )

    async with WikidataClient(settings=quiet, mailto="kw@example.org") as client:
        await client.entities.get("Q42")

    request = httpx_mock.get_requests()[0]
    assert "kw@example.org" in request.headers["user-agent"]
    assert "settings@example.org" not in request.headers["user-agent"]

"""Constructor shortcuts of ``DataCiteClient``."""

import pytest

from bibliofabric.datacite import DataCiteClient, DataCiteSettings


def settings(**overrides) -> DataCiteSettings:
    """Deterministic settings with ``user_agent`` unpinned.

    ``user_agent`` stays ``None`` so the ``User-Agent`` header is built
    from the package metadata plus ``mailto``; the shared ``settings``
    fixture pins it, which would hide the address under test.
    """
    fields: dict = {
        "timeout": 5.0,
        "connect_timeout": None,
        "follow_redirects": False,
        "max_retries": 0,
        "max_retry_wait": 0.05,
        "max_requests_per_second": 1_000_000.0,
        "max_concurrency": 5,
        "rate_limits": {},
        "user_agent": None,
        "mailto": None,
    }
    fields.update(overrides)
    return DataCiteSettings(_env_file=None, **fields)


@pytest.mark.parametrize(
    ("client_kwargs", "address"),
    [
        pytest.param(
            {"settings": settings(), "mailto": "x@example.org"},
            "x@example.org",
            id="mailto_shortcut",
        ),
        pytest.param(
            {"settings": settings(mailto="settings@example.org")},
            "settings@example.org",
            id="settings_mailto",
        ),
    ],
)
async def test_mailto_reaches_the_user_agent(httpx_mock, client_kwargs, address):
    httpx_mock.add_response(text="OK")
    async with DataCiteClient(**client_kwargs) as client:
        await client.heartbeat()
    assert address in httpx_mock.get_requests()[0].headers["User-Agent"]


async def test_mailto_shortcut_overrides_the_settings_value(httpx_mock):
    httpx_mock.add_response(text="OK")
    async with DataCiteClient(
        settings=settings(mailto="settings@example.org"), mailto="x@example.org"
    ) as client:
        await client.heartbeat()
    agent = httpx_mock.get_requests()[0].headers["User-Agent"]
    assert "x@example.org" in agent
    assert "settings@example.org" not in agent


@pytest.mark.parametrize("kwargs", [{}, {"mailto": None}])
async def test_no_mailto_keeps_the_user_agent_plain(kwargs):
    async with DataCiteClient(settings=settings(), **kwargs) as client:
        assert "mailto:" not in client.settings.effective_user_agent()


async def test_datacite_settings_pacing_tiers(monkeypatch):
    monkeypatch.delenv("DATACITE_MAILTO", raising=False)
    monkeypatch.delenv("DATACITE_MAX_REQUESTS_PER_SECOND", raising=False)
    monkeypatch.delenv("DATACITE_MAX_CONCURRENCY", raising=False)

    anon = DataCiteSettings(_env_file=None)
    assert anon.max_requests_per_second == 1.5
    assert anon.max_concurrency == 3

    identified = DataCiteSettings(_env_file=None, mailto="a@example.org")
    assert identified.max_requests_per_second == 3.0
    assert identified.max_concurrency == 5


async def test_datacite_client_constructor_re_evaluates_pacing_tier(monkeypatch):
    monkeypatch.delenv("DATACITE_MAILTO", raising=False)
    monkeypatch.delenv("DATACITE_MAX_REQUESTS_PER_SECOND", raising=False)
    monkeypatch.delenv("DATACITE_MAX_CONCURRENCY", raising=False)

    async with DataCiteClient(mailto="a@example.org") as identified:
        assert identified.settings.max_requests_per_second == 3.0
        assert identified.settings.max_concurrency == 5

    monkeypatch.setenv("DATACITE_MAILTO", "env@example.org")
    async with DataCiteClient(mailto="") as anon:
        assert anon.settings.max_requests_per_second == 1.5
        assert anon.settings.max_concurrency == 3

    custom = DataCiteSettings(
        _env_file=None,
        mailto=None,
        max_requests_per_second=2.0,
        max_concurrency=2,
    )
    async with DataCiteClient(settings=custom, mailto="a@example.org") as overridden:
        assert overridden.settings.mailto == "a@example.org"
        assert overridden.settings.max_requests_per_second == 2.0
        assert overridden.settings.max_concurrency == 2

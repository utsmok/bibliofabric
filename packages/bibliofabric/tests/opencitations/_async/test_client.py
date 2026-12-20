"""Constructor shortcuts of ``OpenCitationsClient``."""

import pytest
from pydantic import SecretStr

from bibliofabric.opencitations import OpenCitationsClient, OpenCitationsSettings

from ..conftest import count_rows


def settings(**overrides) -> OpenCitationsSettings:
    """Deterministic settings with ``user_agent`` unpinned.

    ``user_agent`` stays ``None`` so the ``User-Agent`` header is built
    from the package metadata plus ``mailto``; the shared ``settings``
    fixture pins ``None`` too, but every field is spelled out here so the
    test does not depend on it.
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
    return OpenCitationsSettings(_env_file=None, **fields)


@pytest.mark.parametrize(
    ("overrides", "kwargs", "expected"),
    [
        pytest.param({}, {"mailto": "x@example.org"}, "x@example.org", id="kwarg"),
        pytest.param(
            {"mailto": "settings@example.org"},
            {},
            "settings@example.org",
            id="settings",
        ),
    ],
)
async def test_mailto_reaches_the_user_agent(httpx_mock, overrides, kwargs, expected):
    httpx_mock.add_response(json=count_rows(0))
    async with OpenCitationsClient(settings=settings(**overrides), **kwargs) as client:
        await client.index.citation_count("doi:10.1108/jd-12-2013-0166")
    assert expected in httpx_mock.get_requests()[0].headers["User-Agent"]


async def test_mailto_shortcut_overrides_the_settings_value(httpx_mock):
    httpx_mock.add_response(json=count_rows(0))
    async with OpenCitationsClient(
        settings=settings(mailto="settings@example.org"), mailto="x@example.org"
    ) as client:
        await client.index.citation_count("doi:10.1108/jd-12-2013-0166")
    agent = httpx_mock.get_requests()[0].headers["User-Agent"]
    assert "x@example.org" in agent
    assert "settings@example.org" not in agent


@pytest.mark.parametrize("kwargs", [{}, {"mailto": None}])
async def test_no_mailto_keeps_the_user_agent_plain(kwargs):
    async with OpenCitationsClient(settings=settings(), **kwargs) as client:
        assert "mailto:" not in client.settings.effective_user_agent()


async def test_access_token_sends_redacted_authorization_header(httpx_mock):
    httpx_mock.add_response(json=count_rows(0))
    async with OpenCitationsClient(
        settings=settings(access_token=SecretStr("tok-from-settings"))
    ) as client:
        await client.index.citation_count("doi:10.1108/jd-12-2013-0166")
        assert "authorization" in client._redacted_headers
    assert httpx_mock.get_requests()[0].headers["authorization"] == "tok-from-settings"

    httpx_mock.add_response(json=count_rows(0))
    async with OpenCitationsClient(
        settings=settings(access_token=SecretStr("tok-from-settings")),
        access_token="tok-override",
    ) as client:
        await client.index.citation_count("doi:10.1108/jd-12-2013-0166")
    assert httpx_mock.get_requests()[1].headers["authorization"] == "tok-override"

    httpx_mock.add_response(json=count_rows(0))
    async with OpenCitationsClient(
        settings=settings(access_token=SecretStr("tok-from-settings")),
        access_token="",
    ) as client:
        await client.index.citation_count("doi:10.1108/jd-12-2013-0166")
    assert "authorization" not in httpx_mock.get_requests()[2].headers

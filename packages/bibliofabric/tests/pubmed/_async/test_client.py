"""Client-level behavior: auth parameters, contact parameters, headers."""

import pytest

from bibliofabric import APIError
from bibliofabric.pubmed import PubmedClient, PubmedSettings
from bibliofabric.pubmed.config import common_params

from ..conftest import esearch_envelope, load_fixture, load_fixture_text


async def test_keyless_request_carries_tool_param(httpx_mock, settings):
    httpx_mock.add_response(json=esearch_envelope(["1"]))

    async with PubmedClient(settings=settings) as client:
        await client.ids.search(query="cancer", page_size=1)

    request = httpx_mock.get_requests()[0]
    assert request.url.params["tool"] == "bibliofabric-tests"
    assert "api_key" not in request.url.params


async def test_email_setting_reaches_the_query(httpx_mock):
    httpx_mock.add_response(json=esearch_envelope(["1"]))
    settings = PubmedSettings(
        _env_file=None,
        api_key=None,
        tool="bibliofabric-tests",
        email=" person@example.org ",
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
    )

    async with PubmedClient(settings=settings) as client:
        await client.ids.search(query="cancer", page_size=1)

    assert httpx_mock.get_requests()[0].url.params["email"] == " person@example.org "


async def test_api_key_rides_every_request(httpx_mock, settings):
    httpx_mock.add_response(json=esearch_envelope(["1"]))
    httpx_mock.add_response(
        json={"header": {}, "result": {"uids": ["1"], "1": {"uid": "1"}}}
    )

    async with PubmedClient(settings=settings, api_key="secret123") as client:
        await client.ids.search(query="cancer", page_size=1)
        await client.summaries.by_ids(["1"])

    for request in httpx_mock.get_requests():
        assert request.url.params["api_key"] == "secret123"


async def test_api_key_from_settings_is_used(httpx_mock):
    httpx_mock.add_response(json=esearch_envelope(["1"]))
    settings = PubmedSettings(
        _env_file=None,
        api_key="fromsettings",
        tool=None,
        email=None,
        max_requests_per_second=1_000_000.0,
        max_retries=0,
    )

    async with PubmedClient(settings=settings) as client:
        await client.ids.search(query="cancer", page_size=1)

    assert httpx_mock.get_requests()[0].url.params["api_key"] == "fromsettings"


async def test_error_messages_redact_the_api_key(httpx_mock, settings):
    httpx_mock.add_response(status_code=500, text="boom")

    async with PubmedClient(settings=settings, api_key="secret123") as client:
        try:
            await client.ids.search(query="cancer", page_size=1)
            raise AssertionError("expected APIError")
        except APIError as error:
            assert "secret123" not in str(error)


async def test_settings_defaults_are_keyless_pace():
    settings = PubmedSettings(_env_file=None, api_key=None)
    assert settings.max_requests_per_second == 3.0
    assert settings.max_concurrency == 2
    assert settings.tool == "bibliofabric"


async def test_default_headers_ask_for_json(httpx_mock, settings):
    httpx_mock.add_response(json=esearch_envelope(["1"]))

    async with PubmedClient(settings=settings) as client:
        await client.ids.search(query="cancer", page_size=1)

    assert httpx_mock.get_requests()[0].headers["Accept"] == "application/json"


@pytest.mark.parametrize(
    ("email", "mailto", "expected_email"),
    [
        pytest.param(None, "ops@example.org", "ops@example.org", id="mailto_fallback"),
        pytest.param("", "ops@example.org", "ops@example.org", id="empty_email"),
        pytest.param("   ", "ops@example.org", "ops@example.org", id="blank_email"),
        pytest.param(
            None, "  ops@example.org  ", "ops@example.org", id="trimmed_mailto"
        ),
        pytest.param(
            "dedicated@example.org",
            "ops@example.org",
            "dedicated@example.org",
            id="email_wins_over_mailto",
        ),
        pytest.param(
            " person@example.org ",
            "ops@example.org",
            " person@example.org ",
            id="preserves_raw_email",
        ),
        pytest.param(None, None, None, id="both_unset"),
        pytest.param("", "", None, id="both_empty"),
        pytest.param("   ", "   ", None, id="both_whitespace"),
    ],
)
async def test_common_params_email_and_mailto_fallback(email, mailto, expected_email):
    settings = PubmedSettings(
        _env_file=None,
        api_key=None,
        tool="bibliofabric",
        email=email,
        mailto=mailto,
    )
    params = common_params(settings)
    assert params["tool"] == "bibliofabric"
    if expected_email is None:
        assert "email" not in params
    else:
        assert params["email"] == expected_email


@pytest.mark.parametrize(
    ("api_key", "extra", "expected_pace"),
    [
        pytest.param(None, {}, 3.0, id="keyless_none"),
        pytest.param("", {}, 3.0, id="keyless_empty"),
        pytest.param("   ", {}, 3.0, id="keyless_whitespace"),
        pytest.param("secret", {}, 10.0, id="keyed_default"),
        pytest.param(
            "secret", {"max_requests_per_second": 5.0}, 5.0, id="keyed_explicit_cap"
        ),
        pytest.param(
            "secret",
            {"max_requests_per_second": None},
            None,
            id="keyed_explicit_unlimited",
        ),
    ],
)
async def test_settings_pace_is_key_aware(api_key, extra, expected_pace):
    settings = PubmedSettings(_env_file=None, api_key=api_key, **extra)
    assert settings.max_requests_per_second == expected_pace
    assert settings.max_concurrency == 2


@pytest.mark.parametrize(
    ("base_kwargs", "override_api_key", "expected_pace"),
    [
        pytest.param({"api_key": None}, "secret", 10.0, id="override_adds_key"),
        pytest.param({"api_key": "secret"}, "", 3.0, id="override_clears_key"),
        pytest.param(
            {"api_key": None, "max_requests_per_second": 5.0},
            "secret",
            5.0,
            id="explicit_pace_preserved",
        ),
    ],
)
async def test_client_api_key_override_derives_pace(
    base_kwargs, override_api_key, expected_pace
):
    base = PubmedSettings(_env_file=None, **base_kwargs)
    async with PubmedClient(settings=base, api_key=override_api_key) as client:
        assert client.settings.max_requests_per_second == expected_pace


async def test_client_mailto_shortcut_sets_email_param_and_user_agent(
    httpx_mock, monkeypatch
):
    for var in (
        "PUBMED_API_KEY",
        "PUBMED_EMAIL",
        "PUBMED_MAILTO",
        "PUBMED_USER_AGENT",
        "PUBMED_MAX_REQUESTS_PER_SECOND",
        "PUBMED_MAX_RETRIES",
    ):
        monkeypatch.delenv(var, raising=False)

    httpx_mock.add_response(json=esearch_envelope(["1"]))

    async with PubmedClient(mailto="ops@example.org") as client:
        await client.ids.search(query="cancer", page_size=1)

    request = httpx_mock.get_requests()[0]
    assert request.url.params["email"] == "ops@example.org"
    assert "mailto:ops@example.org" in request.headers["User-Agent"]


async def test_mailto_fallback_reaches_all_five_resources(httpx_mock):
    settings = PubmedSettings(
        _env_file=None,
        api_key=None,
        tool="bibliofabric-tests",
        email=None,
        mailto="ops@example.org",
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
    )
    httpx_mock.add_response(json=esearch_envelope(["43111037"]))
    httpx_mock.add_response(json=load_fixture("esummary.json"))
    httpx_mock.add_response(text=load_fixture_text("efetch.xml"))
    httpx_mock.add_response(json=load_fixture("elink_neighbor.json"))
    httpx_mock.add_response(json=load_fixture("einfo_nodb.json"))

    async with PubmedClient(settings=settings) as client:
        await client.ids.search(query="cancer", page_size=1)
        await client.summaries.by_ids(["43111037"])
        await client.records.by_ids(["43111037"])
        await client.links.related(["43111037"])
        await client.info.databases()

    requests = httpx_mock.get_requests()
    assert len(requests) == 5
    for request in requests:
        assert request.url.params["email"] == "ops@example.org"
        assert "mailto:ops@example.org" in request.headers["User-Agent"]

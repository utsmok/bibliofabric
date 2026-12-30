"""Unit tests for credential redaction; no network access."""

import json
from pathlib import Path

import httpx

from bibliofabric_monitor.redact import (
    REDACTED,
    redact_headers,
    redact_params,
    redact_text,
    redact_url,
)
from bibliofabric_monitor.spec import Req
from bibliofabric_monitor.transport import RecordingClient


def test_redact_params_matches_credential_names_case_insensitively() -> None:
    redacted = redact_params(
        {
            "api_key": "sk-123",
            "MailTo": "researcher@example.org",
            "ACCESS_TOKEN": "tok",
            "key": "k",
            "token": "t",
            "filter": "open_access.is_oa:true",
        }
    )
    assert redacted == {
        "api_key": REDACTED,
        "MailTo": REDACTED,
        "ACCESS_TOKEN": REDACTED,
        "key": REDACTED,
        "token": REDACTED,
        "filter": "open_access.is_oa:true",
    }


def test_redact_headers_replaces_credentials_and_drops_cookies() -> None:
    redacted = redact_headers(
        {
            "Authorization": "Bearer sk-123",
            "X-API-Key": "k",
            "Set-Cookie": "session=abc",
            "User-Agent": "monitor/0.1",
        }
    )
    assert redacted == {
        "Authorization": REDACTED,
        "X-API-Key": REDACTED,
        "User-Agent": "monitor/0.1",
    }


def test_redact_url_rewrites_query_values_only() -> None:
    url = "https://api.example.org/works?filter=x&api_key=secret&token=abc"
    redacted = redact_url(url)
    assert "secret" not in redacted
    assert "abc" not in redacted
    assert redacted.startswith("https://api.example.org/works?filter=x&api_key=")


def test_redact_url_keeps_plain_urls_intact() -> None:
    url = "https://api.openalex.org/works?per_page=1"
    assert redact_url(url) == url


def test_redact_url_preserves_brackets_and_raw_segments() -> None:
    url = "https://api.example.org/items?page[size]=10&api_key=sekrit&filter=a:b#top"
    assert (
        redact_url(url)
        == f"https://api.example.org/items?page[size]=10&api_key={REDACTED}&filter=a:b#top"
    )
    assert redact_url("https://api.example.org/items?api%5Fkey=sekrit&x=1") == (
        f"https://api.example.org/items?api%5Fkey={REDACTED}&x=1"
    )


def test_redacted_marker_is_not_a_secret() -> None:
    assert REDACTED == "[REDACTED]"


def test_redact_text_scrubs_query_auth_and_header_secrets() -> None:
    raw = (
        "Client error for url 'https://api.example.org/x?email=user@example.org"
        "&apikey=supersecret&sort_key=title' Header Authorization: Bearer tok_123 "
        "Cookie: sess_xyz"
    )
    cleaned = redact_text(raw)
    assert "user@example.org" not in cleaned
    assert "supersecret" not in cleaned
    assert "tok_123" not in cleaned
    assert "sess_xyz" not in cleaned
    assert "sort_key=title" in cleaned


def test_redact_headers_matches_sensitive_substring_markers() -> None:
    redacted = redact_headers(
        {
            "crossref-api-key": "Bearer crossref-secret",
            "X-Dataverse-key": "dv-secret",
            "X-App-Key": "wanfang-secret",
            "X-Client-Secret": "client-sec",
            "X-Auth-Token": "auth-tok",
            "Proxy-Authorization": "Basic dXNlcjpwYXNz",
            "Set-Cookie": "session=abc",
            "User-Agent": "monitor/0.1",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
    )
    assert redacted == {
        "crossref-api-key": REDACTED,
        "X-Dataverse-key": REDACTED,
        "X-App-Key": REDACTED,
        "X-Client-Secret": REDACTED,
        "X-Auth-Token": REDACTED,
        "Proxy-Authorization": REDACTED,
        "User-Agent": "monitor/0.1",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }


def test_redact_url_scrubs_userinfo_and_preserves_host_port_ipv6_and_query() -> None:
    assert (
        redact_url("https://user:pass@api.example.test/v1/works")
        == f"https://{REDACTED}@api.example.test/v1/works"
    )
    assert (
        redact_url("https://user:pass@[::1]:8443/path")
        == f"https://{REDACTED}@[::1]:8443/path"
    )
    assert (
        redact_url("https://user@api.example.test:8080/v1?page[size]=10&api_key=sekrit")
        == f"https://{REDACTED}@api.example.test:8080/v1?page[size]=10&api_key={REDACTED}"
    )
    assert (
        redact_url("https://:onlypass@api.example.test/v1#frag")
        == f"https://{REDACTED}@api.example.test/v1#frag"
    )


def test_redact_text_scrubs_custom_headers_and_url_userinfo_without_false_positives() -> (
    None
):
    raw = (
        "Failed request https://user:TEST_INERT_URL_PASS_04@api.example.test/v1/works "
        "and https://token:ipv6pass@[::1]:8443/path "
        "crossref-api-key: Bearer TEST_INERT_CROSSREF_KEY_01 "
        "X-Dataverse-key: TEST_INERT_DATAVERSE_KEY_02 "
        "X-App-Key: TEST_INERT_WANFANG_KEY_03 "
        "User-Agent: monitor/0.1 monkey: banana keynote: welcome sort_key=title"
    )
    cleaned = redact_text(raw)
    for marker in (
        "TEST_INERT_URL_PASS_04",
        "ipv6pass",
        "TEST_INERT_CROSSREF_KEY_01",
        "TEST_INERT_DATAVERSE_KEY_02",
        "TEST_INERT_WANFANG_KEY_03",
    ):
        assert marker not in cleaned
    assert f"https://{REDACTED}@api.example.test/v1/works" in cleaned
    assert f"https://{REDACTED}@[::1]:8443/path" in cleaned
    assert "User-Agent: monitor/0.1" in cleaned
    assert "monkey: banana" in cleaned
    assert "keynote: welcome" in cleaned
    assert "sort_key=title" in cleaned


def test_redact_text_leaves_prose_and_scrubs_a_password_with_an_at_sign() -> None:
    prose = "Key: findings. Primary token: word. The secret: none."
    assert redact_text(prose) == prose
    assert (
        redact_text("see https://user:p@ss@api.example.test/v1")
        == f"see https://{REDACTED}@api.example.test/v1"
    )


async def test_recording_client_redacts_custom_headers_and_url_userinfo(
    tmp_path: Path,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={
                "Content-Type": "text/plain",
                "Set-Cookie": "sid=dropme",
                "X-Dataverse-key": "TEST_INERT_RESP_KEY_05",
            },
            text=(
                "echo https://user:TEST_INERT_URL_PASS_04@api.example.test/v1/works "
                "X-App-Key: TEST_INERT_WANFANG_KEY_03"
            ),
        )

    rows: list[dict[str, object]] = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        client = RecordingClient(
            api="test",
            min_interval=0.0,
            raw_dir=tmp_path,
            sink=rows.append,
            user_agent="monitor/0.1",
            license_allows_excerpt=True,
            http_client=http_client,
        )
        req = Req(
            url="https://user:TEST_INERT_URL_PASS_04@api.example.test/v1/works",
            headers={
                "crossref-api-key": "Bearer TEST_INERT_CROSSREF_KEY_01",
                "X-Dataverse-key": "TEST_INERT_DATAVERSE_KEY_02",
                "X-App-Key": "TEST_INERT_WANFANG_KEY_03",
                "Accept": "application/json",
            },
        )
        outcome = await client.send("probe.redaction", req)

    assert outcome.problem is None
    assert outcome.response is not None
    assert outcome.response.url == f"https://{REDACTED}@api.example.test/v1/works"
    assert len(rows) == 1
    serialized = json.dumps(rows[0])
    for marker in (
        "TEST_INERT_CROSSREF_KEY_01",
        "TEST_INERT_DATAVERSE_KEY_02",
        "TEST_INERT_WANFANG_KEY_03",
        "TEST_INERT_URL_PASS_04",
        "TEST_INERT_RESP_KEY_05",
        "dropme",
    ):
        assert marker not in serialized
    assert rows[0]["request_headers"] == {
        "User-Agent": "monitor/0.1",
        "crossref-api-key": REDACTED,
        "X-Dataverse-key": REDACTED,
        "X-App-Key": REDACTED,
        "Accept": "application/json",
    }
    response_headers = rows[0]["response_headers"]
    assert isinstance(response_headers, dict)
    assert response_headers["content-type"] == "text/plain"
    assert response_headers["x-dataverse-key"] == REDACTED
    assert "set-cookie" not in response_headers

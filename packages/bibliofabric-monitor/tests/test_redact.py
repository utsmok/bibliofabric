"""Unit tests for credential redaction; no network access."""

from bibliofabric_monitor.redact import (
    REDACTED,
    redact_headers,
    redact_params,
    redact_text,
    redact_url,
)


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

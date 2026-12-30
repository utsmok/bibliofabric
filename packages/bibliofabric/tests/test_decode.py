"""Tests for the XML body decoder of the core."""

import httpx
import pytest

from bibliofabric import APIError
from bibliofabric.decode import decode_xml, looks_like_challenge


def _response(text: str) -> httpx.Response:
    return httpx.Response(
        200, text=text, request=httpx.Request("GET", "https://example.org/oai2d")
    )


def test_decode_xml_returns_the_root_element():
    root = decode_xml(
        _response('<feed xmlns="http://www.w3.org/2005/Atom"><title>ok</title></feed>')
    )
    assert root.tag == "{http://www.w3.org/2005/Atom}feed"


def test_invalid_xml_raises_api_error():
    response = _response("<feed><title>broken</feed>")
    with pytest.raises(APIError, match="is not valid XML"):
        decode_xml(response)


def test_the_error_message_quotes_the_body_and_the_parser_error():
    response = _response("<feed><title>broken</feed>")
    with pytest.raises(APIError) as exc_info:
        decode_xml(response)
    message = str(exc_info.value)
    assert "<title>broken</feed>" in message
    assert "mismatched tag" in message or "syntax error" in message


def test_the_error_carries_the_response():
    response = _response("not xml at all")
    with pytest.raises(APIError) as exc_info:
        decode_xml(response)
    assert exc_info.value.response is response


def test_a_long_body_is_truncated_in_the_message():
    response = _response(f"<a>{'x' * 500}</a><b>oops</b>")
    with pytest.raises(APIError) as exc_info:
        decode_xml(response)
    message = str(exc_info.value)
    assert len(message) < 500
    assert message.endswith("...")


def _byte_response(content: bytes, charset: str) -> httpx.Response:
    return httpx.Response(
        200,
        content=content,
        headers={"Content-Type": f"application/xml; charset={charset}"},
        request=httpx.Request("GET", "https://example.org/oai2d"),
    )


def test_a_declared_encoding_wins_over_a_wrong_charset_header():
    body = ('<?xml version="1.0" encoding="utf-8"?><title>caf\u00e9</title>').encode(
        "utf-8"
    )
    root = decode_xml(_byte_response(body, "iso-8859-1"))
    assert root.text == "caf\u00e9"


def test_without_a_declaration_the_charset_header_applies():
    body = "<title>caf\u00e9</title>".encode("iso-8859-1")
    root = decode_xml(_byte_response(body, "iso-8859-1"))
    assert root.text == "caf\u00e9"


def test_a_declaration_without_encoding_leaves_the_charset_header_in_charge():
    body = '<?xml version="1.0"?><title>caf\u00e9</title>'.encode("iso-8859-1")
    root = decode_xml(_byte_response(body, "iso-8859-1"))
    assert root.text == "caf\u00e9"


@pytest.mark.parametrize(
    ("header_name", "header_value"),
    [
        ("x-amzn-waf-action", "captcha"),
        ("X-Amzn-Waf-Action", "challenge"),
        ("X-AMZN-WAF-ACTION", "CAPTCHA"),
    ],
)
def test_looks_like_challenge_detects_aws_waf_header_case_insensitively(
    header_name: str, header_value: str
):
    response = httpx.Response(
        405,
        headers={header_name: header_value},
        text="<!DOCTYPE html><html><head><title>Human Verification</title></head></html>",
        request=httpx.Request("GET", "https://dspace.mit.edu/server/api/core/items/x"),
    )
    assert looks_like_challenge(response) is True


def test_looks_like_challenge_detects_aws_waf_html_markers_within_window():
    response = httpx.Response(
        405,
        text=(
            "<!DOCTYPE html><html><head><title>Human Verification</title>"
            "<script>window.awsWafCookieDomainList=[];window.gokuProps={};</script>"
            "</head></html>"
        ),
        request=httpx.Request(
            "GET", "https://dash.harvard.edu/server/api/core/items/x"
        ),
    )
    assert looks_like_challenge(response) is True


def test_looks_like_challenge_ignores_markers_beyond_challenge_window():
    padding = " " * 2100
    response = httpx.Response(
        405,
        text=f"<!DOCTYPE html><html><body>{padding}gokuProps</body></html>",
        request=httpx.Request("GET", "https://example.org/item"),
    )
    assert looks_like_challenge(response) is False


def test_looks_like_challenge_detects_empty_202():
    response = httpx.Response(
        202,
        content=b"  ",
        request=httpx.Request("GET", "https://example.org/item"),
    )
    assert looks_like_challenge(response) is True


def test_looks_like_challenge_returns_false_for_plain_403_and_405():
    for status in (403, 405):
        response = httpx.Response(
            status,
            json={"error": "denied"},
            request=httpx.Request("GET", "https://example.org/item"),
        )
        assert looks_like_challenge(response) is False

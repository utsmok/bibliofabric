"""Body decoders for the formats the JSON pipeline cannot handle."""

import re
from http import HTTPStatus
from xml.etree import ElementTree

import httpx

from .exceptions import APIError, BlockedError

#: Bodies quoted in a "not valid XML" message stop at this many characters.
_MAX_BODY_CHARS = 120

#: Markers of a bot challenge page, matched against the start of a body
#: that was meant to be data. A challenge answers HTTP 200 or 202, so the
#: status code cannot tell it from the record. The last six are AWS WAF's.
#: Ported from fetchpdf fetchpdf/retrieval/blocked.py (MIT License,
#: Copyright 2026 Dan Elton).
_CHALLENGE_MARKERS = (
    b"recaptcha/challengepage",
    b"cf-browser-verification",
    b"just a moment",
    b"attention required! | cloudflare",
    b"_incapsula_resource",
    b"px-captcha",
    b"gokuprops",
    b"awswafcookiedomainlist",
    b"/.well-known/ddos-guard/js-challenge",
    b"/cdn-cgi/challenge-platform",
    b"cf-chl-",
    b"_cf_chl_opt",
    b"<altcha-widget",
    b"altcha.min.js",
)

#: A challenge page announces itself in its head. Reading further would only
#: match a phrase inside a real document that happens to quote one.
_CHALLENGE_WINDOW = 2048


#: XML declaration encodings the parser must see the raw bytes for. The
#: UTF-16 BOMs precede the ASCII ``<?xml`` declaration, so a body that
#: starts with one must never go through the charset-decoded text path.
_BOMS = (b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff")

#: An ``encoding`` attribute assignment, with the XML 1.0 whitespace
#: around ``=`` allowed.
_ENCODING_ASSIGNMENT = re.compile(rb"encoding\s*=")


def _declares_encoding(content: bytes) -> bool:
    """Whether the body names its own encoding: a BOM or ``encoding=``.

    Only the XML declaration counts, so the search stops at its ``?>``.
    """
    if content.startswith(_BOMS):
        return True
    head = content.lstrip()
    if not head.startswith(b"<?xml"):
        return False
    end = head.find(b"?>")
    if end == -1:
        return False
    return _ENCODING_ASSIGNMENT.search(head[:end]) is not None


def _xml_source(response: httpx.Response) -> bytes | str:
    """Return the body to parse: raw bytes unless the header must decide.

    An encoding the body names itself (a BOM or the ``encoding`` attribute of
    the XML declaration) wins over the charset header, so those bytes go to
    the parser untouched and a wrong header cannot corrupt the text. For any
    other body the charset header applies when the response has one.
    """
    content = response.content
    if response.charset_encoding is None or _declares_encoding(content):
        return content
    return response.text


def decode_xml(response: httpx.Response) -> ElementTree.Element:
    """Parse the XML body of ``response`` and return the root element.

    Raises :class:`APIError` when the body is not well-formed XML; the
    message quotes the first characters of the body and the parser error,
    with the response attached.
    """
    source = _xml_source(response)
    try:
        return ElementTree.fromstring(source)
    except ElementTree.ParseError as error:
        if looks_like_challenge(response):
            raise BlockedError(
                f"API answered a bot challenge page instead of XML "
                f"(status {response.status_code})",
                response=response,
            ) from error
        body = " ".join(response.text.split())
        if len(body) > _MAX_BODY_CHARS:
            body = f"{body[:_MAX_BODY_CHARS]}..."
        prefix = (
            f"{body} is not valid XML" if body else "Response body is not valid XML"
        )
        raise APIError(f"{prefix}: {error}", response=response) from error


__all__ = ["decode_xml", "looks_like_challenge"]


def looks_like_challenge(response: httpx.Response) -> bool:
    """Return whether ``response`` carries a bot challenge instead of data.

    AWS WAF sets the ``x-amzn-waf-action`` header on challenge and captcha
    responses (commonly HTTP 405 or 202) and answers HTTP 202 with an empty
    body when its challenge is armed, while bot walls also answer HTTP 200,
    403, or 405 with an HTML challenge page. Either answer says nothing about
    the record that was asked for.
    """
    if "x-amzn-waf-action" in response.headers:
        return True
    body = response.content
    if response.status_code == HTTPStatus.ACCEPTED and not body.strip():
        return True
    head = body[:_CHALLENGE_WINDOW].lower().lstrip()
    return head.startswith(b"<") and any(
        marker in head for marker in _CHALLENGE_MARKERS
    )

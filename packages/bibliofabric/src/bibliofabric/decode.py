"""Body decoders for the formats the JSON pipeline cannot handle."""

from xml.etree import ElementTree

import httpx

from .exceptions import APIError

#: Bodies quoted in a "not valid XML" message stop at this many characters.
_MAX_BODY_CHARS = 120


def _declares_encoding(content: bytes) -> bool:
    """Whether the body names its own encoding: a UTF-8 BOM or ``encoding=``.

    Only the XML declaration counts, so the search stops at its ``?>``.
    """
    if content.startswith(b"\xef\xbb\xbf"):
        return True
    head = content.lstrip()
    if not head.startswith(b"<?xml"):
        return False
    return b"encoding=" in head[: head.find(b"?>")]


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
        body = " ".join(response.text.split())
        if len(body) > _MAX_BODY_CHARS:
            body = f"{body[:_MAX_BODY_CHARS]}..."
        prefix = (
            f"{body} is not valid XML" if body else "Response body is not valid XML"
        )
        raise APIError(f"{prefix}: {error}", response=response) from error


__all__ = ["decode_xml"]

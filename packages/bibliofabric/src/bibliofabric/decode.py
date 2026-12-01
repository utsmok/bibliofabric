"""Body decoders for the formats the JSON pipeline cannot handle."""

from xml.etree import ElementTree

import httpx

from .exceptions import APIError

#: Bodies quoted in a "not valid XML" message stop at this many characters.
_MAX_BODY_CHARS = 120


def decode_xml(response: httpx.Response) -> ElementTree.Element:
    """Parse the XML body of ``response`` and return the root element.

    Raises :class:`APIError` when the body is not well-formed XML; the
    message quotes the first characters of the body and the parser error,
    with the response attached.
    """
    source: bytes | str = (
        response.content if response.charset_encoding is None else response.text
    )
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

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
    try:
        return ElementTree.fromstring(response.text)
    except ElementTree.ParseError as error:
        body = " ".join(response.text.split())
        if len(body) > _MAX_BODY_CHARS:
            body = f"{body[:_MAX_BODY_CHARS]}..."
        raise APIError(
            f"{body} is not valid XML: {error}", response=response
        ) from error


__all__ = ["decode_xml"]

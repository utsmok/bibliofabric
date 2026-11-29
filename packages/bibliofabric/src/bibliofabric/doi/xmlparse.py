"""Readers for the XML answers of the DOI System proxy."""

from xml.etree import ElementTree

import httpx

from bibliofabric import APIError, attached_request, validate_model

from .models import RedirectLocation


def parse_locations(response: httpx.Response) -> list[RedirectLocation]:
    """Parse the XML of ``?action=showurls`` into :class:`RedirectLocation`.

    The proxy answers ``<locations><location ... /></locations>`` with every
    URL it could redirect to. Raises :class:`APIError` with the request and
    response attached for a body that is not that document, and
    :class:`ValidationError` for a location without an ``href``.
    """
    request = attached_request(response)
    try:
        root = ElementTree.fromstring(response.text)
    except ElementTree.ParseError as error:
        raise APIError(
            f"The proxy's redirect listing is not well-formed XML: {error}.",
            request=request,
            response=response,
        ) from error
    if root.tag != "locations":
        raise APIError(
            f"The proxy's redirect listing has root {root.tag!r} instead of "
            "'locations'.",
            request=request,
            response=response,
        )
    return [
        validate_model(
            RedirectLocation, dict(element.attrib), request=request, response=response
        )
        for element in root.iter("location")
    ]


__all__ = ["parse_locations"]

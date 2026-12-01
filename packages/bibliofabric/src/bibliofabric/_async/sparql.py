"""Shared sender for SPARQL endpoints.

Wikidata's query service and the OpenCitations SPARQL endpoints speak the
same wire shape: the query travels in a ``query`` parameter (GET) or a form
body (POST), the wanted representation goes in the ``Accept`` header, and
endpoint extras (such as Wikidata's ``format=json``) travel alongside the
query. ``run_sparql`` also validates the SPARQL 1.1 JSON answer into a
:class:`~bibliofabric.sparql.SparqlResult`.
"""

from collections.abc import Mapping
from typing import Any

import httpx

from ..exceptions import ConfigurationError, attached_request, validate_model
from ..sparql import SparqlResult
from .client import BaseApiClient


async def send_sparql(
    client: BaseApiClient,
    endpoint: str,
    query: str,
    *,
    method: str = "GET",
    accept: str | None = None,
    timeout: float | None = None,
    extra_params: Mapping[str, Any] | None = None,
) -> httpx.Response:
    """Send one SPARQL request to ``endpoint`` and return the response.

    A blank query raises :class:`ConfigurationError` before any request.
    ``method`` compares case-insensitively; anything but ``GET`` or ``POST``
    raises :class:`ConfigurationError`. ``GET`` sends the query and
    ``extra_params`` as query parameters; ``POST`` sends them as a form body
    and passes ``retry=True``, because a SPARQL request only reads.
    ``accept`` travels as the ``Accept`` header when given.
    """
    if not query.strip():
        raise ConfigurationError("The SPARQL query must be non-empty.")
    sent_method = method.upper()
    if sent_method not in ("GET", "POST"):
        raise ConfigurationError(
            f"The SPARQL method must be 'GET' or 'POST', got {sent_method!r}."
        )
    extras = dict(extra_params) if extra_params else {}
    headers = {"Accept": accept} if accept is not None else None
    if sent_method == "POST":
        return await client.request(
            "POST",
            endpoint,
            data={**extras, "query": query},
            headers=headers,
            timeout=timeout,
            retry=True,
        )
    return await client.request(
        "GET",
        endpoint,
        params={**extras, "query": query},
        headers=headers,
        timeout=timeout,
    )


async def run_sparql(
    client: BaseApiClient,
    endpoint: str,
    query: str,
    *,
    method: str = "GET",
    accept: str | None = "application/sparql-results+json",
    timeout: float | None = None,
    extra_params: Mapping[str, Any] | None = None,
) -> SparqlResult:
    """Send one SPARQL request and validate the SPARQL 1.1 JSON answer.

    A ``SELECT`` answer carries ``results``; an ``ASK`` answer carries
    ``boolean``. A body of another shape raises
    :class:`~bibliofabric.ValidationError` with the request and response
    attached.
    """
    response = await send_sparql(
        client,
        endpoint,
        query,
        method=method,
        accept=accept,
        timeout=timeout,
        extra_params=extra_params,
    )
    return validate_model(
        SparqlResult,
        client._parse_body(response),
        request=attached_request(response),
        response=response,
    )

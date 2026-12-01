"""Client for ``/ref/doctype``, the document type table.

The doctype route answers a non-Solr envelope:
``{"response": {"lst": ..., "result": {"doc": [...]}}}`` where each ``doc``
holds ``{"str": [code, label]}`` and optionally ``{"arr": {"doc": [...]}}``
with the subtypes. The framework ``Resource`` envelope hooks do not fit, so
this resource reads the route directly.
"""

from typing import Any

import httpx
from pydantic import TypeAdapter, ValidationError as PydanticValidationError

from bibliofabric import BaseApiClient
from bibliofabric.exceptions import APIError, ValidationError

from ..models import Doctype

_DOCTYPE_LIST = TypeAdapter(list[Doctype])


def _validate_doctypes(
    data: list[Doctype],
    *,
    request: httpx.Request | None = None,
    response: httpx.Response | None = None,
) -> list[Doctype]:
    try:
        return _DOCTYPE_LIST.validate_python(data)
    except PydanticValidationError as error:
        raise ValidationError(
            f"Failed to validate doctype list: {error}",
            raw=data,
            error=error,
            model_name="Doctype",
            request=request,
            response=response,
        ) from error


def parse_doctypes(body: Any) -> list[Doctype]:
    """Parse the ``/ref/doctype`` envelope into a type list."""
    if isinstance(body, dict) and "error" in body:
        raise APIError(f"HAL answered an error envelope: {body}", body=body)
    response = body.get("response", {}) if isinstance(body, dict) else {}
    result = response.get("result", {}) if isinstance(response, dict) else {}
    docs = result.get("doc", []) if isinstance(result, dict) else []
    types: list[Doctype] = []
    for doc in docs:
        if not isinstance(doc, dict):
            continue
        code, label = _pair(doc.get("str"))
        children = [
            Doctype(code=sub_code, label=sub_label)
            for sub_code, sub_label in (
                _pair(sub.get("str"))
                for sub in ((doc.get("arr") or {}).get("doc") or [])
                if isinstance(sub, dict)
            )
            if sub_code
        ]
        types.append(Doctype(code=code, label=label, children=children))
    return types


def _pair(value: Any) -> tuple[str, str]:
    """Return the ``(code, label)`` pair of one ``str`` entry."""
    if not isinstance(value, list) or not value:
        return "", ""
    code, *rest = value
    return str(code), str(rest[0]) if rest else ""


class DocumentTypesResource:
    """Client for ``/ref/doctype``.

    The route takes no paging and answers the full table in one request.
    """

    def __init__(self, client: BaseApiClient) -> None:
        """Build the doctype client over an owning :class:`HalClient`."""
        self._client = client

    async def list_types(self) -> list[Doctype]:
        """Return the document types with their subtypes."""
        response = await self._client.request(
            "GET", "ref/doctype", params={"wt": "json"}
        )
        body = self._client._parse_body(response)
        return _validate_doctypes(
            parse_doctypes(body),
            request=response.request,
            response=response,
        )


__all__ = ["DocumentTypesResource", "parse_doctypes"]

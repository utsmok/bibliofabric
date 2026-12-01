"""Client for the v2 lookup routes of the NSF award search.

The lookup routes back the award search web UI: code-to-name maps for the
fixed vocabularies, and prefix searches over people, institutions, and
programs. Every route is public and answers without a key. The routes are
single requests, not paged.
"""

from types import GenericAlias
from typing import Any
from urllib.parse import quote

from pydantic import BaseModel, TypeAdapter, ValidationError as PydanticValidationError

from bibliofabric import (
    BaseApiClient,
    ConfigurationError,
    ValidationError,
    attached_request,
    validate_model,
)

from ..models import (
    CodeNameMap,
    CongressionalDistricts,
    Institution,
    PrincipalInvestigator,
    Program,
    ProgramElement,
    ProgramReference,
    RefineResponse,
)

#: Most lookup routes cap one answer at 300 records.
_LOOKUP_LIMIT = 300

_list_adapter_cache: dict[type[Any], TypeAdapter] = {}


def _list_type(model: type[Any]) -> TypeAdapter:
    """Return the cached ``list[model]`` adapter."""
    adapter = _list_adapter_cache.get(model)
    if adapter is None:
        list_type: Any = GenericAlias(list, (model,))
        adapter = TypeAdapter(list_type)
        _list_adapter_cache[model] = adapter
    return adapter


def _encode_segment(value: str, name: str) -> str:
    """Validate and percent-encode a single lookup path segment."""
    cleaned = value.strip()
    if not cleaned:
        raise ConfigurationError(f"{name} must not be empty.")
    return quote(cleaned, safe="")


class LookupsResource:
    """Client for the fixed vocabularies and the lookup searches."""

    def __init__(self, client: BaseApiClient) -> None:
        """Build the lookups client over an owning :class:`NsfAwardsClient`."""
        self._client = client

    async def _get_map(self, path: str) -> dict[str, str]:
        """GET one code-to-name route and validate its JSON object."""
        response = await self._client.request("GET", path)
        body = self._client._parse_body(response)
        parsed = validate_model(
            CodeNameMap,
            body,
            request=attached_request(response),
            response=response,
        )
        return parsed.root

    async def _get_list[M: BaseModel](self, path: str, model: type[M]) -> list[M]:
        """GET one lookup path and validate its JSON list into ``model``."""
        response = await self._client.request("GET", path)
        body = self._client._parse_body(response)
        try:
            return _list_type(model).validate_python(body)
        except PydanticValidationError as error:
            raise ValidationError(
                f"Invalid {model.__name__} list payload.",
                raw=body,
                error=error,
                model_name=model.__name__,
                request=attached_request(response),
                response=response,
            ) from error

    async def org_names(self) -> dict[str, str]:
        """Map NSF organization codes to long names."""
        return await self._get_map("v2/orgNames")

    async def states(self) -> dict[str, str]:
        """Map state and territory codes to names."""
        return await self._get_map("v2/states")

    async def countries(self) -> dict[str, str]:
        """Map country codes to names."""
        return await self._get_map("v2/countries")

    async def instruments(self) -> dict[str, str]:
        """Map transaction type codes to names."""
        return await self._get_map("v2/instruments")

    async def congressional_districts(self, state_code: str) -> list[str]:
        """List the congressional district codes of one state."""
        encoded = _encode_segment(state_code, "state_code")
        response = await self._client.request(
            "GET", f"v2/congDistCodeByState/{encoded}"
        )
        body = self._client._parse_body(response)
        parsed = validate_model(
            CongressionalDistricts,
            body,
            request=attached_request(response),
            response=response,
        )
        return parsed.root

    async def principal_investigators(
        self, query: str, limit: int = _LOOKUP_LIMIT
    ) -> list[PrincipalInvestigator]:
        """Find people whose names match ``query``."""
        encoded = _encode_segment(query, "query")
        return await self._get_list(
            f"v2/piLookup/{encoded}/{limit}", PrincipalInvestigator
        )

    async def institutions(
        self, query: str, limit: int = _LOOKUP_LIMIT
    ) -> list[Institution]:
        """Find institutions whose names match ``query``."""
        encoded = _encode_segment(query, "query")
        return await self._get_list(
            f"v2/institutionsLookup/{encoded}/{limit}", Institution
        )

    async def programs(self, query: str, limit: int = _LOOKUP_LIMIT) -> list[Program]:
        """Find funding programs whose names match ``query``."""
        encoded = _encode_segment(query, "query")
        return await self._get_list(f"v2/programsLookup/{encoded}/{limit}", Program)

    async def program_elements(
        self, query: str, *, include_admin: bool = False, limit: int = _LOOKUP_LIMIT
    ) -> list[ProgramElement]:
        """Find program elements whose names match ``query``.

        ``include_admin`` adds the administrative program elements the web
        UI keeps behind a toggle.
        """
        encoded = _encode_segment(query, "query")
        flag = "true" if include_admin else "false"
        return await self._get_list(
            f"v2/pgmElesLookup/{encoded}/{flag}/{limit}", ProgramElement
        )

    async def program_references(
        self, query: str, limit: int = _LOOKUP_LIMIT
    ) -> list[ProgramReference]:
        """Find program references matching ``query``.

        Live queries returned an empty list for every tested input; the
        route answers 200 with an empty list rather than an error.
        """
        encoded = _encode_segment(query, "query")
        return await self._get_list(
            f"v2/pgmRefsLookup/{encoded}/{limit}", ProgramReference
        )


__all__ = ["LookupsResource", "RefineResponse"]

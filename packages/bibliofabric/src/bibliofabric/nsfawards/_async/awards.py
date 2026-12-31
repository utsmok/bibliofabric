"""Client for the NSF v1 award routes."""

from collections.abc import Sequence
from typing import Any, override
from urllib.parse import quote

from bibliofabric import (
    ConfigurationError,
    NotFoundError,
    attached_request,
    validate_model,
)

from ..dialect import NSFAWARDS_DIALECT
from ..models import Award, RefineBucket, RefineResponse
from .resources import NsfAwardsResource

_REFINE_PATH = "v2/refine"


class AwardsResource(NsfAwardsResource[Award]):
    """Client for award records: search, by-id, project outcomes, facets.

    The search route requires ``offset + rpp`` to stay at or under the
    10,000-record window, and broad queries report a display-capped total
    of 10,000. ``get()`` fetches ``v1/awards/{id}.json``; unknown ids
    answer an empty record list with HTTP 200, which raises
    :class:`NotFoundError`. ``exists()`` uses the same read because the
    gateway answers HEAD 200 for every id, present or not.
    """

    path = "v1/awards.json"
    model = Award
    dialect = NSFAWARDS_DIALECT
    batch_size = 25

    @override
    def _build_batch_params(self, field: str, values: Sequence[str]) -> dict[str, Any]:
        """Join one chunk of award ids into a comma-separated ``id`` filter."""
        if field != "id":
            raise ConfigurationError(
                f"{type(self).__name__} batches by 'id' only, got {field!r}."
            )
        return {"id": ",".join(values)}

    @override
    def _item_path(self, id: str | int) -> str:
        """Return the by-id route for ``id``."""
        normalized = self._normalize_id(str(id))
        if not normalized or normalized in {".", ".."}:
            raise ConfigurationError(
                f"{type(self).__name__}._item_path requires a valid non-empty id."
            )
        return f"v1/awards/{quote(normalized, safe='')}.json"

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when the id answers an award record.

        The gateway answers every ``HEAD`` with 200, so the probe reads the
        by-id route instead.
        """
        try:
            await self.get(id)
        except NotFoundError:
            return False
        return True

    async def project_outcomes(
        self,
        id: str | int,
        *,
        params: dict[str, Any] | None = None,
    ) -> Award:
        """Fetch the project outcomes report record of one award.

        The route answers the same body as ``get()`` today, with the
        outcomes report carried in ``project_outcomes_report``.
        """
        normalized = self._normalize_id(str(id))
        if not normalized or normalized in {".", ".."}:
            raise ConfigurationError(
                f"{type(self).__name__}.project_outcomes requires a valid non-empty id."
            )
        encoded_id = quote(normalized, safe="")
        response = await self._client.request(
            "GET", f"v1/awards/{encoded_id}/projectoutcomes.json", params=params
        )
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            records = self._unwrapper.results(body)
        if not records:
            raise NotFoundError(
                "No award found for the requested id.",
                body=body,
                request=attached_request(response),
                response=response,
            )
        return validate_model(
            self.model,
            records[0],
            request=attached_request(response),
            response=response,
        )

    async def refine(
        self,
        filters: dict[str, Any] | None = None,
        *,
        query: str | None = None,
        params: dict[str, Any] | None = None,
    ) -> dict[str, list[RefineBucket]]:
        """Fetch the facet buckets of a search on ``v2/refine``.

        The answer maps filter field names, for example
        ``inst.ctry_code`` or ``org_code_dir``, to buckets of ``key`` and
        ``docCount``. The filters travel as raw query parameters under the
        v2 field names, since the route shares its grammar with the award
        search web UI rather than the v1 filter list.
        """
        query_params = {
            **({} if filters is None else filters),
            **({} if query is None else {"keyword": query}),
            **({} if params is None else params),
        }
        response = await self._client.request("GET", _REFINE_PATH, params=query_params)
        body = self._client._parse_body(response)
        parsed = validate_model(
            RefineResponse, body, request=attached_request(response), response=response
        )
        return parsed.root


__all__ = ["AwardsResource"]

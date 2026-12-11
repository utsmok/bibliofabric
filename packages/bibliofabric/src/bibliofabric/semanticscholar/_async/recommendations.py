"""Client for the Semantic Scholar Recommendations API."""

from collections.abc import Mapping, Sequence
from typing import Any

import httpx

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.exceptions import APIError, ConfigurationError

from ..dialect import SEMANTICSCHOLAR_RECOMMENDATIONS_BASE_URL
from ..models import Paper
from .resources import id_path, strip_site_url


class RecommendationsResource:
    """Client for the ``/recommendations/v1`` routes.

    Both routes answer ``{"recommendedPapers": [...]}`` and work without an
    API key; ``for_list`` is more restricted upstream and may answer 400 on
    the anonymous pool.
    """

    def __init__(self, client: BaseApiClient, *, base_url: str | None = None) -> None:
        """Build the resource; ``base_url`` defaults to the Recommendations API.

        The client passes its ``recommendations_base_url`` argument here, so
        a test can point the whole client at one mock server.
        """
        self._client = client
        self._base_url = base_url or SEMANTICSCHOLAR_RECOMMENDATIONS_BASE_URL

    async def for_paper(
        self,
        id: str,
        *,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> list[Paper]:
        """Return papers related to ``id`` (``GET /papers/forpaper/{id}``).

        ``id`` takes the same forms as a paper get (``DOI:``,
        ``ARXIV:``, a bare S2 id, a semanticscholar.org paper URL, and so
        on). ``params`` adds query parameters the method does not name,
        such as ``from`` (``recent``, the default, or ``all-cs``).
        """
        query_params: dict[str, Any] = dict(params or {})
        if select:
            query_params["fields"] = ",".join(select)
        if page_size is not None:
            query_params["limit"] = page_size
        response = await self._client.request(
            "GET",
            f"{self._base_url}/papers/forpaper/{id_path(strip_site_url(id))}",
            params=query_params or None,
        )
        body = self._client._parse_body(response)
        return self._parse(response, body)

    async def for_list(
        self,
        positive_paper_ids: Sequence[str],
        negative_paper_ids: Sequence[str] = (),
        *,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
    ) -> list[Paper]:
        """Return recommendations for a list of papers (``POST /papers/``).

        ``positive_paper_ids`` steers toward these papers;
        ``negative_paper_ids`` steers away. Both take the same id forms
        as a paper get, semanticscholar.org paper URLs included. The POST
        is read-only and is sent with retries.
        """
        if isinstance(positive_paper_ids, str) or isinstance(negative_paper_ids, str):
            raise ConfigurationError(
                "for_list takes sequences of paper ids, not a single string; "
                "wrap the id in a list, or call for_paper() for one id."
            )
        if not positive_paper_ids and not negative_paper_ids:
            raise ConfigurationError(
                "at least one positive or negative paper id is required."
            )
        params: dict[str, Any] = {}
        if select:
            params["fields"] = ",".join(select)
        if page_size is not None:
            params["limit"] = page_size
        response = await self._client.request(
            "POST",
            f"{self._base_url}/papers/",
            params=params or None,
            json={
                "positivePaperIds": [
                    strip_site_url(paper_id) for paper_id in positive_paper_ids
                ],
                "negativePaperIds": [
                    strip_site_url(paper_id) for paper_id in negative_paper_ids
                ],
            },
            retry=True,
        )
        body = self._client._parse_body(response)
        return self._parse(response, body)

    def _parse(self, response: httpx.Response, body: Any) -> list[Paper]:
        """Validate the ``recommendedPapers`` records of one answer.

        A body without a ``recommendedPapers`` list is an upstream fault
        and raises :class:`APIError`; it never parses as an empty list.
        """
        papers = body.get("recommendedPapers") if isinstance(body, dict) else None
        if not isinstance(papers, list):
            raise APIError(
                'The recommendations API answered without a "recommendedPapers" list.',
                body=body,
                request=attached_request(response),
                response=response,
            )
        return [
            validate_model(
                Paper,
                record,
                request=attached_request(response),
                response=response,
            )
            for record in papers
            if record is not None
        ]


__all__ = ["RecommendationsResource"]

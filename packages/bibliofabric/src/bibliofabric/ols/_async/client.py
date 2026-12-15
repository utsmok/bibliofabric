"""Async OLS4 client; the single source of truth for the sync twin."""

import logging
from functools import cached_property
from typing import Any

import httpx

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings
from bibliofabric.exceptions import APIError
from bibliofabric.paging import Page

from ..config import OlsSettings
from ..dialect import OLS_API_BASE_URL, OLS_SEARCH_PATH, OLS_SELECT_PATH
from ..models import OlsTerm
from .terms import TermsResource

logger = logging.getLogger(__name__)


class OlsClient(BaseApiClient):
    """Client for the EBI Ontology Lookup Service 4.

    The API needs no credentials and serves every route from one host.
    ``search`` runs the Solr full-text query, ``select`` the Solr
    autocomplete query, and ``terms.get`` reads a single term by IRI.
    """

    def __init__(
        self,
        settings: OlsSettings | None = None,
        *,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
        mailto: str | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
            mailto: Contact address appended to the ``User-Agent``; an
                explicit value overrides the settings ``mailto``.
        """
        resolved = resolve_settings(settings, OlsSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or OLS_API_BASE_URL,
            settings=resolved,
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    async def search(
        self,
        q: str,
        *,
        ontology: str | None = None,
        exact: bool = False,
        rows: int | None = None,
    ) -> Page[OlsTerm]:
        """Search terms across the loaded ontologies (``GET /api/search``).

        Args:
            q: The free-text query.
            ontology: Restrict the query to one ontology id
                (``efo``, ``hp``, ``mondo``, ...).
            exact: Match whole labels only instead of token prefixes.
            rows: Cap on hits (the API default is 10).

        Returns:
            A page whose ``results`` are terms ranked best first;
            ``page.total`` is the number of matches and ``page.meta``
            keeps the rest of the Solr envelope (``responseHeader``,
            ``facet_counts``).
        """
        params = self._query_params(q, ontology=ontology, rows=rows)
        if exact:
            params["exact"] = "true"
        response, solr, meta = await self._get_solr(OLS_SEARCH_PATH, params)
        return Page(
            results=self._terms(solr, response),
            total=_num_found(solr),
            meta=meta,
        )

    async def select(
        self,
        q: str,
        *,
        ontology: str | None = None,
        rows: int | None = None,
    ) -> list[OlsTerm]:
        """Suggest terms for autocomplete pickers (``GET /api/select``).

        ``select`` matches term labels, synonyms, and short forms with a
        prefix-leaning query; it returns terms only (no obsoletes unless
        nothing else matches). The answer is a plain list ordered best
        first.
        """
        params = self._query_params(q, ontology=ontology, rows=rows)
        response, solr, _meta = await self._get_solr(OLS_SELECT_PATH, params)
        return self._terms(solr, response)

    @cached_property
    def terms(self) -> TermsResource:
        """The single-term route ``/api/ontologies/{ontology}/terms/{iri}``."""
        return TermsResource(self)

    def _query_params(
        self,
        q: str,
        *,
        ontology: str | None,
        rows: int | None,
    ) -> dict[str, Any]:
        """Build the parameters ``search`` and ``select`` share."""
        params: dict[str, Any] = {"q": q}
        if ontology is not None:
            params["ontology"] = ontology
        if rows is not None:
            params["rows"] = str(rows)
        return params

    async def _get_solr(
        self, path: str, params: dict[str, Any]
    ) -> tuple[httpx.Response, dict[str, Any], dict[str, Any]]:
        """GET one Solr-shaped route.

        Returns the response, its ``response`` object, and the envelope
        minus ``response`` (for :attr:`Page.meta`). A body without a
        Solr-shaped ``response`` object raises :class:`APIError` instead
        of reading as zero hits.
        """
        response = await self.request("GET", path, params=params)
        body = self._parse_body(response)
        solr = body.get("response") if isinstance(body, dict) else None
        if not isinstance(solr, dict) or not isinstance(solr.get("docs"), list):
            raise APIError(
                f"The OLS4 {path} route answered "
                f"{body.__class__.__name__} without a Solr response envelope.",
                request=attached_request(response),
                response=response,
            )
        meta = {key: value for key, value in body.items() if key != "response"}
        return response, solr, meta

    def _terms(self, solr: dict[str, Any], response: httpx.Response) -> list[OlsTerm]:
        """Validate the ``docs`` of a Solr response into terms."""
        return [
            validate_model(
                OlsTerm, doc, request=attached_request(response), response=response
            )
            for doc in solr["docs"]
        ]


def _num_found(solr: dict[str, Any]) -> int | None:
    """Return ``numFound`` from a Solr response object, ``None`` when absent."""
    found = solr.get("numFound")
    return None if found is None else int(found)


__all__ = ["OlsClient"]

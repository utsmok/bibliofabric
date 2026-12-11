"""Client for the SPARQL endpoint at ``/sparql``."""

import re
from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from bibliofabric._async.sparql import run_sparql, send_sparql
from bibliofabric.exceptions import ConfigurationError
from bibliofabric.sparql import SparqlBinding, SparqlResult

from ..dialect import SPARQL_LIMIT_MAX

#: A ``LIMIT`` or ``OFFSET`` clause with its number inside the query text.
#: ``iterate()`` sets both itself, so a query carrying its own clause
#: would truncate or repeat the walk.
_PAGING_CLAUSE = re.compile(r"\b(?:LIMIT|OFFSET)\s+\d", re.IGNORECASE)

#: One SPARQL comment (``#`` to the end of the line), string literal
#: (short or long form, with escapes), or IRI reference. ``iterate()``
#: scrubs these before it looks for a paging clause, so a mention of
#: ``LIMIT 10`` inside a comment or literal does not reject the query.
_COMMENT_LITERAL_OR_IRI = re.compile(
    r'"""(?:[^"\\]|\\.|"(?!""))*"""'
    r"|'''(?:[^'\\]|\\.|'(?!''))*'''"
    r'|"(?:[^"\\\n]|\\.)*"'
    r"|'(?:[^'\\\n]|\\.)*'"
    r"|<[^<>\n]*>"
    r"|#[^\n]*"
)


def _scrub_comments_and_literals(query: str) -> str:
    """Replace SPARQL comments, string literals, and IRIs with spaces.

    Only a ``LIMIT`` or ``OFFSET`` the query executes must reject it, so
    text inside comments, literals, and IRI references is blanked first.
    """
    return _COMMENT_LITERAL_OR_IRI.sub(" ", query)


if TYPE_CHECKING:
    from .client import MeshClient

#: ``format`` values of the endpoint mapped to their ``Accept`` headers.
#: ``JSON``, ``XML``, ``CSV``, and ``TSV`` answer SELECT queries; the RDF
#: forms answer CONSTRUCT queries.
_ACCEPT_FORMATS = {
    "JSON": "application/sparql-results+json",
    "XML": "application/sparql-results+xml",
    "CSV": "text/csv",
    "TSV": "text/tab-separated-values",
    "RDF/XML": "application/rdf+xml",
    "JSON-LD": "application/ld+json",
    "TURTLE": "text/turtle",
    "N3": "text/n3",
}


class SparqlResource:
    """Client for the MeSH SPARQL endpoint.

    The endpoint shares the host of the lookup and record routes, so the
    resource runs through the main client's limiter and settings. A
    SELECT answer carries ``head`` and ``results``; an ASK answer carries
    ``boolean``. The endpoint caps SELECT answers at 1000 rows per
    request and pages the rest through ``offset``.

    Malformed queries answer HTTP 500 with a plain-text parser message;
    that raises :class:`~bibliofabric.exceptions.APIError`.
    """

    def __init__(self, client: "MeshClient") -> None:
        """Build the resource on the main client."""
        self._client = client

    async def query(
        self,
        query: str,
        *,
        inference: bool = False,
        offset: int = 0,
        limit: int = SPARQL_LIMIT_MAX,
        year: str | None = None,
        timeout: float | None = None,
    ) -> SparqlResult:
        """Run a SELECT or ASK query with ``GET`` and return the typed answer.

        Args:
            query: The SPARQL query string.
            inference: ``True`` adds the subclasses and subproperties of
                every class and property the query names.
            offset: First row to return; page through larger result sets.
            limit: Rows per request, 1 to 1000 (the endpoint default).
            year: Query a past MeSH graph (``"2026"`` and back) instead of
                the current one; ``client.lookup.years()`` lists the values.
            timeout: Per-request timeout override in seconds.

        Returns:
            The SPARQL 1.1 JSON answer as a
            :class:`~bibliofabric.sparql.SparqlResult`; use ``rows()`` for
            plain ``variable -> value`` dictionaries.
        """
        return await run_sparql(
            self._client,
            "sparql",
            query,
            accept="application/sparql-results+json",
            timeout=timeout,
            extra_params=self._params(
                inference=inference, offset=offset, limit=limit, year=year
            ),
        )

    async def query_post(
        self,
        query: str,
        *,
        inference: bool = False,
        offset: int = 0,
        limit: int = SPARQL_LIMIT_MAX,
        year: str | None = None,
        timeout: float | None = None,
    ) -> SparqlResult:
        """Run a SELECT or ASK query with ``POST`` and return the typed answer.

        Long queries belong in a ``POST`` body, where URL length limits do
        not apply. The POST only reads, so the request carries the
        framework's transient-failure retries.
        """
        return await run_sparql(
            self._client,
            "sparql",
            query,
            method="POST",
            accept="application/sparql-results+json",
            timeout=timeout,
            extra_params=self._params(
                inference=inference, offset=offset, limit=limit, year=year
            ),
        )

    async def query_text(
        self,
        query: str,
        *,
        output_format: str = "CSV",
        inference: bool = False,
        year: str | None = None,
        timeout: float | None = None,
    ) -> str:
        """Run a query and return the raw body in the requested format.

        ``output_format`` accepts ``JSON``, ``XML``, ``CSV``, ``TSV`` (for
        SELECT and ASK) and ``RDF/XML``, ``JSON-LD``, ``TURTLE``, ``N3``
        (for CONSTRUCT). Only :meth:`query` and :meth:`query_post` parse
        the typed JSON shape; the body here passes through as text.
        """
        accept = _ACCEPT_FORMATS.get(output_format)
        if accept is None:
            raise ConfigurationError(
                f"output_format must be one of {sorted(_ACCEPT_FORMATS)}, "
                f"got {output_format!r}."
            )
        response = await send_sparql(
            self._client,
            "sparql",
            query,
            accept=accept,
            timeout=timeout,
            extra_params={
                "format": output_format,
                "inference": "true" if inference else "false",
                **({"year": year} if year is not None else {}),
            },
        )
        return response.text

    async def iterate(
        self,
        query: str,
        *,
        page_size: int = SPARQL_LIMIT_MAX,
        limit: int | None = None,
        inference: bool = False,
        year: str | None = None,
        timeout: float | None = None,
    ) -> AsyncIterator[SparqlBinding]:
        """Iterate over the rows of a SELECT query, 1000 per request.

        The walk pages through the endpoint's ``offset`` parameter and
        stops on a page that carries fewer rows than ``page_size``. The
        query must not carry its own ``LIMIT`` or ``OFFSET``: the walker
        sets both, and ``iterate()`` rejects a query that does.
        ``limit`` caps the total number of rows; ``limit=0``
        sends no request.

        Raises:
            ConfigurationError: ``page_size`` is out of range, ``limit``
                is negative, or ``query`` carries its own ``LIMIT`` or
                ``OFFSET`` clause.
        """
        if not 0 < page_size <= SPARQL_LIMIT_MAX:
            raise ConfigurationError(
                f"page_size must be between 1 and {SPARQL_LIMIT_MAX}, got {page_size}."
            )
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must be non-negative, got {limit}.")
        clause = _PAGING_CLAUSE.search(_scrub_comments_and_literals(query))
        if clause is not None:
            raise ConfigurationError(
                "query must not carry its own LIMIT or OFFSET: iterate() "
                f"pages with the endpoint offset itself; found {clause.group(0)!r}."
            )
        offset = 0
        yielded = 0
        while True:
            if limit is not None and yielded >= limit:
                return
            result = await self.query(
                query,
                inference=inference,
                offset=offset,
                limit=page_size,
                year=year,
                timeout=timeout,
            )
            bindings = result.results.bindings if result.results is not None else []
            for binding in bindings:
                yield binding
                yielded += 1
                if limit is not None and yielded >= limit:
                    return
            if len(bindings) < page_size:
                return
            offset += page_size

    @staticmethod
    def _params(
        *,
        inference: bool,
        offset: int,
        limit: int,
        year: str | None,
    ) -> dict[str, str]:
        """Build the endpoint parameters that travel beside the query."""
        if offset < 0:
            raise ConfigurationError(f"offset must be non-negative, got {offset}.")
        if not 0 < limit <= SPARQL_LIMIT_MAX:
            raise ConfigurationError(
                f"limit must be between 1 and {SPARQL_LIMIT_MAX}, got {limit}."
            )
        params = {
            "inference": "true" if inference else "false",
            "offset": str(offset),
            "limit": str(limit),
        }
        if year is not None:
            if not year.strip():
                raise ConfigurationError("year must be non-empty when given.")
            params["year"] = year
        return params


__all__ = ["SparqlResource"]

"""Async client for the DOI System proxy at doi.org; source of the sync twin."""

import logging
from collections.abc import Sequence
from urllib.parse import urlencode

import httpx
from pydantic import BaseModel

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.cache import ResponseCache
from bibliofabric.concurrency import run_bounded, run_chunks
from bibliofabric.config import resolve_settings
from bibliofabric.exceptions import APIError, ConfigurationError, NotFoundError

from ..config import DoiSettings
from ..dialect import (
    DOI_BASE_URL,
    doi_path,
    normalize_doi,
    ra_chunks,
    strip_doi_form,
)
from ..media_types import (
    BIBLIOGRAPHY,
    BIBTEX,
    CSL_JSON,
    DATACITE_JSON,
    RIS,
    SCHEMAORG_JSONLD,
)
from ..models import (
    AgencyAnswer,
    CslItem,
    DataciteRecord,
    HandleRecord,
    RedirectLocation,
    SchemaOrgThing,
)
from ..xmlparse import parse_locations

logger = logging.getLogger(__name__)

#: The query string that asks the proxy for its redirect listing.
_SHOWURLS_QUERY = "action=showurls"

#: Media type per named citation format; any other ``format`` value is a
#: CSL style name sent on ``text/x-bibliography``.
_CITATION_MEDIA_TYPES = {"bibtex": BIBTEX, "ris": RIS}

#: The format value that returns the parsed CSL JSON item.
_CSL_JSON_FORMAT = "csl-json"


class DoiClient(BaseApiClient):
    """Client for the DOI System proxy server at ``https://doi.org``.

    The proxy needs no credentials. It resolves DOIs (``resolve``,
    ``locations``), looks up registration agencies (``/ra/``), serves
    Handle.net records (``/api/handles/``), and negotiates metadata
    representations on plain DOI URLs (``text``, ``raw``, and the typed
    shortcuts ``csl``, ``datacite``, ``schema_org``).

    The negotiation requests follow the resolver's redirect to the
    registration agency's data server by default; :meth:`resolve` keeps
    redirects off so a caller can inspect the resolver's 302 response.
    """

    def __init__(
        self,
        settings: DoiSettings | None = None,
        *,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            mailto: Contact address for the ``User-Agent``; overrides the
                ``mailto`` value of ``settings``.
            base_url: Proxy base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, DoiSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or DOI_BASE_URL,
            settings=resolved,
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    async def agencies(
        self,
        dois: str | Sequence[str],
        *,
        concurrency: int | None = None,
    ) -> list[AgencyAnswer]:
        """Return the registration agency of one or many DOIs.

        Sends ``GET /ra/{doi}`` with the DOIs joined by commas. A request
        carries at most :data:`~bibliofabric.doi.dialect.RA_BATCH_SIZE` DOIs and stays
        under :data:`~bibliofabric.doi.dialect.RA_MAX_PATH_CHARS` characters, so a long
        list takes several requests. ``concurrency`` caps the chunks in flight
        for this call; ``None`` uses the client's configured
        ``max_concurrency``. Every entry arrives as HTTP 200: known
        DOIs carry ``RA``, unknown ones a ``status`` string, both modeled as
        :class:`~bibliofabric.doi.models.AgencyAnswer`. The result order follows the
        request order across requests. The argument takes a bare DOI, a DOI
        URL, or a ``doi:`` string; anything else is sent as given, and the
        proxy answers ``Invalid DOI``.
        """
        names = [dois] if isinstance(dois, str) else list(dois)
        if not names:
            raise ConfigurationError("agencies() needs at least one DOI.")
        encoded = [doi_path(strip_doi_form(name)) for name in names]
        if any(not doi for doi in encoded):
            raise ConfigurationError("agencies() got a blank DOI.")
        chunks = list(ra_chunks(encoded))

        async def fetch_chunk(chunk: str) -> list[AgencyAnswer]:
            response = await self.request("GET", f"ra/{chunk}")
            return self._agency_answers(response, f"/ra/{chunk}")

        chunk_answers = await run_chunks(
            fetch_chunk,
            chunks,
            concurrency=concurrency,
            default_concurrency=self.settings.max_concurrency,
        )
        return [answer for group in chunk_answers for answer in group]

    async def agency(self, doi: str) -> AgencyAnswer:
        """Return the registration agency answer for one DOI."""
        path = f"ra/{doi_path(strip_doi_form(doi))}"
        response = await self.request("GET", path)
        answers = self._agency_answers(response, f"/{path}")
        if not answers:
            raise APIError(
                f"/ra/ answered no entry for {doi!r}.",
                request=attached_request(response),
                response=response,
            )
        return answers[0]

    def _agency_answers(
        self, response: httpx.Response, path: str
    ) -> list[AgencyAnswer]:
        """Validate every entry of one ``/ra/`` answer."""
        body = self._parse_body(response)
        if not isinstance(body, list):
            raise APIError(
                f"{path} answered a non-list body.",
                body=body,
                request=attached_request(response),
                response=response,
            )
        return [
            validate_model(
                AgencyAnswer,
                entry,
                request=attached_request(response),
                response=response,
            )
            for entry in body
        ]

    async def handle(
        self,
        doi: str,
        *,
        index: int | Sequence[int] | None = None,
        value_type: str | Sequence[str] | None = None,
        auth: bool = False,
        cert: bool = False,
    ) -> HandleRecord:
        """Return the Handle.net record of a DOI.

        Sends ``GET /api/handles/{doi}`` and validates the answer into
        :class:`~bibliofabric.doi.models.HandleRecord`. ``index`` and
        ``value_type`` restrict the returned values; each takes one value
        or a list, and the proxy answers the values that match any of
        them. ``auth=True``
        bypasses the proxy cache and asks the primary handle server;
        ``cert=True`` asks for an authenticated answer from it. An unknown
        DOI answers HTTP 404, which raises
        :class:`bibliofabric.exceptions.NotFoundError`. An HTTP 200 answer
        whose ``responseCode`` is neither 1 nor 200 raises
        :class:`bibliofabric.exceptions.APIError`.
        """
        params: list[tuple[str, str]] = []
        selectors = (("index", index, "index"), ("type", value_type, "value_type"))
        for key, values, label in selectors:
            if values is None:
                continue
            if isinstance(values, int | str):
                entries: Sequence[int | str] = [values]
            elif isinstance(values, Sequence):
                entries = values
            else:
                raise ConfigurationError(
                    f"handle() {label} takes one value or a list of values, "
                    f"got {values!r}."
                )
            for value in entries:
                if isinstance(value, bool) or not str(value).strip():
                    raise ConfigurationError(
                        f"handle() {label} entries must be non-empty strings "
                        f"or integer indexes, got {value!r}."
                    )
                params.append((key, str(value).strip()))
        if auth:
            params.append(("auth", "true"))
        if cert:
            params.append(("cert", "true"))
        response = await self._handle_request(doi, params)
        return self._handle_record(response)

    async def _handle_request(
        self, doi: str, params: list[tuple[str, str]]
    ) -> httpx.Response:
        """Send one ``GET /api/handles/{doi}`` request with optional filters."""
        path = f"api/handles/{doi_path(normalize_doi(doi))}"
        if params:
            # The query string travels in the path: ``index`` and ``type``
            # may repeat, which the framework's mapping of parameters
            # cannot express.
            path = f"{path}?{urlencode(params)}"
        return await self.request("GET", path)

    def _handle_record(self, response: httpx.Response) -> HandleRecord:
        """Validate one handle record and reject failure response codes.

        The proxy answers HTTP 200 for every record it fetched; a
        ``responseCode`` other than 1 (success) or 200 (values not found)
        is an upstream failure, raised as
        :class:`bibliofabric.exceptions.APIError`.
        """
        body = self._parse_body(response)
        record = validate_model(
            HandleRecord,
            body,
            request=attached_request(response),
            response=response,
        )
        if record.response_code not in (1, 200):
            message = f"responseCode {record.response_code}"
            if record.message:
                message = f"{message}: {record.message}"
            raise APIError(
                f"The proxy answered HTTP 200 with {message}.",
                body=body,
                request=attached_request(response),
                response=response,
            )
        return record

    async def landing_url(self, doi: str) -> str:
        """Return the landing page URL stored in the DOI's handle record.

        Reads the ``URL`` entry of the record without fetching the landing
        page itself. A DOI whose record has no ``URL`` value raises
        :class:`bibliofabric.exceptions.APIError`;
        :meth:`locations` lists the URLs of a multiple-resolution DOI.
        """
        response = await self._handle_request(doi, [])
        record = self._handle_record(response)
        for value in record.values:
            if value.type == "URL" and isinstance(value.data.value, str):
                return value.data.value
        raise APIError(
            f"The handle record of {doi} has no URL value.",
            request=attached_request(response),
            response=response,
        )

    async def resolve(self, doi: str) -> httpx.Response:
        """Return the proxy's answer to ``GET https://doi.org/{doi}``.

        The request asks for ``text/html``, so the proxy answers 302 with
        the landing page URL in the ``Location`` header and a small HTML
        body titled "Handle Redirect". The request forces
        ``follow_redirects=False``, so the response is the 302 itself even
        when ``DOI_FOLLOW_REDIRECTS=true``. An unknown DOI answers 404,
        which raises :class:`bibliofabric.exceptions.NotFoundError`.
        """
        return await self.request(
            "GET",
            doi_path(normalize_doi(doi)),
            headers={"Accept": "text/html"},
            follow_redirects=False,
        )

    async def locations(self, doi: str) -> list[RedirectLocation]:
        """Return every URL the proxy could redirect a DOI to.

        Sends ``GET https://doi.org/{doi}?action=showurls``, the proxy's XML
        listing. An ordinary DOI has two entries: the landing page
        (``mode="legacy"``) and the registration agency's metadata server
        (``http_role="conneg"``, with a ``href_template``). A
        multiple-resolution DOI lists its further locations. An unknown DOI
        answers 404, which raises
        :class:`bibliofabric.exceptions.NotFoundError`.
        """
        response = await self.request(
            "GET", f"{doi_path(normalize_doi(doi))}?{_SHOWURLS_QUERY}"
        )
        return parse_locations(response)

    async def text(self, doi: str, media_type: str) -> str:
        """Return a negotiated representation as text.

        Sends ``GET https://doi.org/{doi}`` with the given ``Accept`` header
        and follows the resolver's redirect to the registration agency's
        data server. BibTeX, RIS, the XML dialects, and a formatted citation
        come back as text. A JSON media type raises
        :class:`bibliofabric.exceptions.ConfigurationError`, because those
        parse into typed models; use :meth:`csl`, :meth:`datacite`, or
        :meth:`schema_org` for them. The agency answering HTTP 204 (no
        metadata available) raises
        :class:`bibliofabric.exceptions.NotFoundError`. A media type the
        agency does not answer raises
        :class:`bibliofabric.exceptions.APIError` with its HTTP 406. The
        client compares the answered ``Content-Type`` with the requested
        media type; a server that answers another type, such as a publisher
        HTML page, raises :class:`bibliofabric.exceptions.APIError` instead
        of returning foreign content. Media type parameters
        (``; charset=utf-8``, a ``; q=`` weight) do not take part in the
        comparison.
        """
        if _base_media_type(media_type) in {CSL_JSON, DATACITE_JSON, SCHEMAORG_JSONLD}:
            raise ConfigurationError(
                f"{media_type!r} parses into a typed model; use csl(), "
                "datacite(), or schema_org() instead of text()."
            )
        response = await self._negotiated(doi, media_type)
        self._check_negotiated(doi, media_type, response)
        return response.text

    async def csl(self, doi: str) -> CslItem:
        """Return the CSL JSON record of a DOI.

        A shortcut for the CSL JSON media type with a typed answer; see
        :meth:`text` for the request shape and the error behavior.
        """
        return await self._json_content(doi, CSL_JSON, CslItem)

    async def datacite(self, doi: str) -> DataciteRecord:
        """Return the DataCite JSON record of a DOI.

        A shortcut for the DataCite JSON media type with a typed answer;
        see :meth:`text` for the request shape and the error behavior.
        """
        return await self._json_content(doi, DATACITE_JSON, DataciteRecord)

    async def schema_org(self, doi: str) -> SchemaOrgThing:
        """Return the schema.org JSON-LD document of a DOI.

        A shortcut for the schema.org JSON-LD media type with a typed
        answer; see :meth:`text` for the request shape and the error
        behavior.
        """
        return await self._json_content(doi, SCHEMAORG_JSONLD, SchemaOrgThing)

    async def citation(self, doi: str, format: str = "apa") -> str | CslItem:
        """Return a formatted citation for one DOI.

        Sends ``GET https://doi.org/{doi}`` with the ``Accept`` header of
        the format and follows the resolver's redirect, like the other
        negotiation methods; see :meth:`text` for the error behavior.

        ``format`` takes ``"apa"`` (the default), ``"bibtex"``,
        ``"ris"``, ``"csl-json"``, or any other CSL style name
        (``"chicago-author-date"``, ``"vancouver"``, ...), which travels
        as ``Accept: text/x-bibliography; style=<name>``. The text
        formats return the agency's answer as ``str``;
        ``"csl-json"`` returns the parsed
        :class:`~bibliofabric.doi.models.CslItem`. The format value is
        matched case-insensitively for the four named formats and passed
        through as given for a style name.

        An unknown DOI answers HTTP 404 and raises
        :class:`bibliofabric.exceptions.NotFoundError`; a format the
        DOI's registration agency does not serve answers HTTP 406 and
        raises :class:`bibliofabric.exceptions.APIError`; an agency with
        no metadata for the DOI answers HTTP 204 and raises
        :class:`bibliofabric.exceptions.NotFoundError`. A blank
        ``format`` raises
        :class:`bibliofabric.exceptions.ConfigurationError`.
        """
        requested = format.strip()
        if not requested:
            raise ConfigurationError("format must be a non-empty string.")
        name = requested.lower()
        if name == _CSL_JSON_FORMAT:
            return await self.csl(doi)
        media_type = _CITATION_MEDIA_TYPES.get(
            name, f"{BIBLIOGRAPHY}; style={requested}"
        )
        return await self.text(doi, media_type)

    async def citations(
        self,
        dois: str | Sequence[str],
        format: str = "apa",
        *,
        concurrency: int | None = None,
    ) -> list[str | CslItem]:
        """Return formatted citations for many DOIs, in request order.

        Sends one negotiation request per DOI with at most ``concurrency``
        tasks in flight; ``None`` keeps the client's configured
        ``max_concurrency``. Accepts one DOI or a sequence, each in any
        form :func:`~bibliofabric.doi.dialect.normalize_doi` reads. The
        first failure raises and cancels the remaining requests.
        """
        names = [dois] if isinstance(dois, str) else list(dois)
        if not names:
            raise ConfigurationError("citations() needs at least one DOI.")
        if concurrency is not None and concurrency <= 0:
            raise ConfigurationError(
                f"concurrency must be positive, got {concurrency}."
            )
        bound = self.settings.max_concurrency if concurrency is None else concurrency

        async def cite(doi: str) -> str | CslItem:
            return await self.citation(doi, format)

        return await run_bounded(cite, names, bound)

    async def _json_content[E: BaseModel](
        self, doi: str, media_type: str, model: type[E]
    ) -> E:
        """Request one JSON media type and return its validated model."""
        response = await self._negotiated(doi, media_type)
        self._check_negotiated(doi, media_type, response)
        return validate_model(
            model,
            self._parse_body(response),
            request=attached_request(response),
            response=response,
        )

    def _check_negotiated(
        self, doi: str, media_type: str, response: httpx.Response
    ) -> None:
        """Raise when the negotiation answered HTTP 204 or a foreign type."""
        if response.status_code == httpx.codes.NO_CONTENT:
            raise NotFoundError(f"{doi} answered no {media_type} metadata (HTTP 204).")
        requested = _base_media_type(media_type)
        answered = _base_media_type(response.headers.get("content-type", ""))
        if answered and answered != requested:
            raise APIError(
                f"The metadata server answered {answered!r} for the requested "
                f"{requested!r}.",
                request=attached_request(response),
                response=response,
            )

    async def raw(
        self,
        doi: str,
        media_type: str,
        *,
        follow_redirects: bool = True,
    ) -> bytes:
        """Return the un-parsed bytes of a negotiated representation.

        The request follows the resolver's redirect by default, so the
        bytes are the agency's metadata answer; pass
        ``follow_redirects=False`` to receive the resolver's 302 body
        ("Handle Redirect"). To read the ``Location`` header of the 302,
        use :meth:`resolve`.
        """
        response = await self._negotiated(
            doi, media_type, follow_redirects=follow_redirects
        )
        return response.content

    async def _negotiated(
        self, doi: str, media_type: str, *, follow_redirects: bool = True
    ) -> httpx.Response:
        """Send one content negotiation request with an ``Accept`` header."""
        media_type = media_type.strip()
        if not media_type:
            raise ConfigurationError("media_type must be a non-empty string.")
        return await self.request(
            "GET",
            doi_path(normalize_doi(doi)),
            headers={"Accept": media_type},
            follow_redirects=follow_redirects,
        )


def _base_media_type(media_type: str) -> str:
    """Return ``media_type`` without parameters, in lower case."""
    return media_type.split(";", 1)[0].strip().lower()


__all__ = ["DoiClient"]

"""Shared OAI-PMH 2.0 harvester for repository endpoints.

The answers are XML; this client parses them with the standard library and
types the envelope, headers, sets, and metadata formats. Record metadata
stays a raw XML string because its schema depends on the metadata prefix;
with the ``oai_dc`` prefix the record also carries the typed
:class:`bibliofabric.oai.OaiDublinCore` parse, and with the
``oai_cerif_openaire`` prefix the typed CERIF parse of
:mod:`bibliofabric.oai_cerif`.
"""

import logging
from collections.abc import AsyncIterator
from typing import Any

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.exceptions import (
    APIError,
    BadResumptionTokenError,
    ConfigurationError,
    NotFoundError,
    OaiRequestError,
    attached_request,
)
from bibliofabric.oai import (
    CONFIGURATION_ERROR_CODES,
    EMPTY_ERROR_CODES,
    NOT_FOUND_ERROR_CODES,
    OAI_LIST_VERBS,
    OAI_NAMESPACE,
    RESTARTABLE_ERROR_CODES,
    OaiFormats,
    OaiHeader,
    OaiIdentifiers,
    OaiIdentify,
    OaiIdentifyResponse,
    OaiMetadataFormat,
    OaiPage,
    OaiRecord,
    OaiRecordResponse,
    OaiRecords,
    OaiResumptionToken,
    OaiSet,
    OaiSets,
    _container,
    _error,
    _header,
    _list_page,
    _raw,
    _record,
    _resumption_token,
    _text,
    _wrap,
)

from ..decode import decode_xml

logger = logging.getLogger(__name__)


class OaiPmhResource:
    """Harvester for the six OAI-PMH 2.0 verbs of one repository.

    Args:
        client: The HTTP client that sends the requests; its ``Accept``
            header should fit XML answers.
        endpoint: Absolute URL of the OAI-PMH endpoint.
        error_status: HTTP status the repository answers with when the body
            carries an OAI-PMH ``error`` element (Zenodo uses 422);
            ``None`` means the repository answers errors with HTTP 200, the
            OAI-PMH default, and every error status raises as usual.

    ``list_records`` and ``list_identifiers`` accept ``from_``, ``until``,
    ``oai_set``, and ``resumption_token``; the ``iterate_records`` and
    ``iterate_identifiers`` helpers follow the resumption tokens until the
    repository reports the end of the list, and ``iterate_pages`` yields
    the raw pages of one chain, with the serialized ``<record>`` elements
    and the typed ``error`` of a page when the caller asks for them.
    """

    def __init__(
        self,
        client: BaseApiClient,
        *,
        endpoint: str,
        error_status: int | None = None,
    ) -> None:
        self._client = client
        self._endpoint = endpoint
        self._error_status = error_status

    async def identify(self) -> OaiIdentifyResponse:
        """Return the repository identity (``Identify``)."""
        response = await self._fetch("Identify", {})
        root = decode_xml(response)
        self._raise_for_error(root, response=response)
        element = _container(root, "Identify", response=response)
        identify = OaiIdentify(
            repository_name=_text(element, "repositoryName"),
            base_url=_text(element, "baseURL"),
            protocol_version=_text(element, "protocolVersion"),
            earliest_datestamp=_text(element, "earliestDatestamp"),
            deleted_record=_text(element, "deletedRecord"),
            granularity=_text(element, "granularity"),
            admin_emails=[
                (item.text or "")
                for item in element.findall(f"{OAI_NAMESPACE}adminEmail")
            ],
        )
        return _wrap(OaiIdentifyResponse(identify=identify), root)

    async def list_metadata_formats(
        self, *, identifier: str | None = None
    ) -> OaiFormats:
        """Return the metadata prefixes the repository offers."""
        params = {"identifier": identifier} if identifier else {}
        response = await self._fetch("ListMetadataFormats", params)
        root = decode_xml(response)
        self._raise_for_error(root, response=response)
        element = _container(root, "ListMetadataFormats", response=response)
        formats = [
            OaiMetadataFormat(
                metadata_prefix=_text(item, "metadataPrefix"),
                schema_url=_text(item, "schema"),
                metadata_namespace=_text(item, "metadataNamespace"),
            )
            for item in element.findall(f"{OAI_NAMESPACE}metadataFormat")
        ]
        return _wrap(OaiFormats(formats=formats), root)

    async def list_sets(self, *, resumption_token: str | None = None) -> OaiSets:
        """Return one page of sets; pass the resumption token for the next page.

        A blank ``resumption_token`` counts as absent, so it requests the
        first page instead of sending ``resumptionToken=``.
        """
        token = _blank_token_is_none(resumption_token)
        response = await self._fetch("ListSets", _without_nones(resumptionToken=token))
        root = decode_xml(response)
        error = _error(root)
        if error is not None and error.code in EMPTY_ERROR_CODES:
            return _wrap(OaiSets(), root)
        self._raise_for_error(root, error, response=response)
        element = _container(root, "ListSets", response=response)
        sets = [
            OaiSet(
                set_spec=_text(item, "setSpec"),
                set_name=_text(item, "setName"),
                set_description=_raw(item, "setDescription"),
            )
            for item in element.findall(f"{OAI_NAMESPACE}set")
        ]
        return _wrap(
            OaiSets(sets=sets, resumption_token=_resumption_token(element)),
            root,
        )

    async def list_identifiers(
        self,
        metadata_prefix: str = "oai_dc",
        *,
        from_: str | None = None,
        until: str | None = None,
        oai_set: str | None = None,
        resumption_token: str | None = None,
    ) -> OaiIdentifiers:
        """Return one page of record headers.

        With ``resumption_token`` the request sends only ``verb`` and
        ``resumptionToken``, as OAI-PMH 2.0 requires; ``from_``, ``until``,
        and ``oai_set`` select the first page. A blank ``resumption_token``
        counts as absent.
        """
        prefix = _prefix(metadata_prefix)
        token = _blank_token_is_none(resumption_token)
        params = (
            _without_nones(resumptionToken=token)
            if token is not None
            else _list_params(prefix, from_=from_, until=until, oai_set=oai_set)
        )
        response = await self._fetch("ListIdentifiers", params)
        root = decode_xml(response)
        error = _error(root)
        if error is not None and error.code in EMPTY_ERROR_CODES:
            return _wrap(OaiIdentifiers(), root)
        self._raise_for_error(root, error, response=response)
        element = _container(root, "ListIdentifiers", response=response)
        headers = [_header(item) for item in element.findall(f"{OAI_NAMESPACE}header")]
        return _wrap(
            OaiIdentifiers(
                headers=headers,
                resumption_token=_resumption_token(element),
            ),
            root,
        )

    async def list_records(
        self,
        metadata_prefix: str = "oai_dc",
        *,
        from_: str | None = None,
        until: str | None = None,
        oai_set: str | None = None,
        resumption_token: str | None = None,
    ) -> OaiRecords:
        """Return one page of records with raw metadata payloads.

        With ``resumption_token`` the request sends only ``verb`` and
        ``resumptionToken``, as OAI-PMH 2.0 requires; ``from_``, ``until``,
        and ``oai_set`` select the first page. A blank ``resumption_token``
        counts as absent.
        """
        prefix = _prefix(metadata_prefix)
        token = _blank_token_is_none(resumption_token)
        params = (
            _without_nones(resumptionToken=token)
            if token is not None
            else _list_params(prefix, from_=from_, until=until, oai_set=oai_set)
        )
        response = await self._fetch("ListRecords", params)
        root = decode_xml(response)
        error = _error(root)
        if error is not None and error.code in EMPTY_ERROR_CODES:
            return _wrap(OaiRecords(), root)
        self._raise_for_error(root, error, response=response)
        element = _container(root, "ListRecords", response=response)
        records = [
            _record(item, prefix) for item in element.findall(f"{OAI_NAMESPACE}record")
        ]
        return _wrap(
            OaiRecords(
                records=records,
                resumption_token=_resumption_token(element),
            ),
            root,
        )

    async def get_record(
        self, identifier: str, metadata_prefix: str = "oai_dc"
    ) -> OaiRecordResponse:
        """Return one record by its OAI identifier (``oai:arxiv.org:<id>``)."""
        wanted = identifier.strip()
        if not wanted:
            raise ConfigurationError("identifier must be a non-empty string.")
        response = await self._fetch(
            "GetRecord",
            {"identifier": wanted, "metadataPrefix": _prefix(metadata_prefix)},
        )
        root = decode_xml(response)
        self._raise_for_error(root, response=response)
        element = _container(root, "GetRecord", response=response)
        record_el = element.find(f"{OAI_NAMESPACE}record")
        if record_el is None:
            raise NotFoundError(
                f"The repository answered no record for {identifier!r}.",
                request=attached_request(response),
                response=response,
            )
        record = _record(record_el, _prefix(metadata_prefix))
        return _wrap(OaiRecordResponse(record=record), root)

    async def iterate_pages(
        self,
        verb: str,
        *,
        metadata_prefix: str = "oai_dc",
        from_: str | None = None,
        until: str | None = None,
        oai_set: str | None = None,
        resumption_token: str | OaiResumptionToken | None = None,
        limit: int | None = None,
        include_raw: bool = False,
    ) -> AsyncIterator[OaiPage]:
        """Yield the pages of one ``List*`` resumption chain.

        ``verb`` is one of ``ListRecords``, ``ListIdentifiers``, or
        ``ListSets``. A page fills the item list that fits its verb
        (``records``, ``headers``, or ``sets``); ``ListRecords`` pages also
        fill ``raw_records`` with the serialized ``<record>`` elements when
        ``include_raw`` is true. The token of a page carries its ``cursor``
        and ``complete_list_size`` when the repository sends them, and
        ``response_date`` keeps the answer's ``responseDate``.

        Pass ``resumption_token`` (the token string or an
        :class:`OaiResumptionToken`) to resume a chain; that first request
        sends only ``verb`` and ``resumptionToken``, as OAI-PMH 2.0
        requires. ``limit`` stops the walk once it has served that many
        items in total; the page that crosses the limit is yielded whole.
        Iteration stops when a page carries no new token, when a blank
        token arrives (an empty ``resumptionToken`` element means the list
        is complete), when a repository repeats a token of the chain
        (immediately or after several pages), and on an error page. For
        ``ListSets`` the request sends no ``metadataPrefix``, and
        ``from_``, ``until``, and ``oai_set`` are rejected: OAI-PMH 2.0
        section 4.6 gives ``ListSets`` only an optional resumption token.

        An answer whose error code is ``noRecordsMatch`` or
        ``noSetHierarchy`` ends the walk with one page whose ``error``
        carries the typed :class:`OaiError` and whose item lists are empty;
        every other error code raises the mapped exception, so a caller can
        catch ``BadResumptionTokenError`` and restart the chain from the
        first page. Raised errors carry the ``request`` and ``response``
        of the failed call.
        """
        if verb not in OAI_LIST_VERBS:
            raise ConfigurationError(
                "verb must be one of ListRecords, ListIdentifiers, ListSets, "
                f"got {verb!r}."
            )
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must be >= 0, got {limit}.")
        if limit == 0:
            return
        if verb == "ListSets" and (
            from_ is not None or until is not None or oai_set is not None
        ):
            raise ConfigurationError(
                "ListSets takes no from, until, or oai_set argument "
                "(OAI-PMH 2.0 section 4.6); pass them on ListRecords or "
                "ListIdentifiers only."
            )
        prefix = "" if verb == "ListSets" else _prefix(metadata_prefix)
        token = (
            resumption_token.token
            if isinstance(resumption_token, OaiResumptionToken)
            else resumption_token
        )
        if token is not None and not token.strip():
            # An empty resumptionToken element means the chain is complete.
            return
        seen = 0
        seen_tokens: set[str] = set()
        while True:
            if token is not None:
                if token in seen_tokens:
                    logger.warning(
                        "The OAI repository repeated resumption token %r; "
                        "ending the walk to avoid a cycle.",
                        token,
                    )
                    return
                seen_tokens.add(token)
                params = _without_nones(resumptionToken=token)
            elif verb == "ListSets":
                params = {}
            else:
                params = _list_params(prefix, from_=from_, until=until, oai_set=oai_set)
            response = await self._fetch(verb, params)
            root = decode_xml(response)
            error = _error(root)
            if error is not None and error.code in EMPTY_ERROR_CODES:
                yield OaiPage(
                    error=error,
                    response_date=root.findtext(f"{OAI_NAMESPACE}responseDate"),
                )
                return
            self._raise_for_error(root, error, response=response)
            element = _container(root, verb, response=response)
            page = _list_page(verb, element, prefix, include_raw=include_raw)
            page.response_date = root.findtext(f"{OAI_NAMESPACE}responseDate")
            yield page
            seen += len(page.records) + len(page.headers) + len(page.sets)
            if limit is not None and seen >= limit:
                return
            next_token = page.resumption_token.token if page.resumption_token else None
            if not next_token or not next_token.strip():
                return
            token = next_token

    async def iterate_records(
        self,
        metadata_prefix: str = "oai_dc",
        *,
        from_: str | None = None,
        until: str | None = None,
        oai_set: str | None = None,
        limit: int | None = None,
    ) -> AsyncIterator[OaiRecord]:
        """Yield every record that matches, following resumption tokens."""
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must be >= 0, got {limit}.")
        if limit == 0:
            return
        seen = 0
        async for page in self.iterate_pages(
            "ListRecords",
            metadata_prefix=metadata_prefix,
            from_=from_,
            until=until,
            oai_set=oai_set,
            limit=limit,
        ):
            for record in page.records:
                yield record
                seen += 1
                if limit is not None and seen >= limit:
                    return

    async def iterate_identifiers(
        self,
        metadata_prefix: str = "oai_dc",
        *,
        from_: str | None = None,
        until: str | None = None,
        oai_set: str | None = None,
        limit: int | None = None,
    ) -> AsyncIterator[OaiHeader]:
        """Yield every record header that matches, following resumption tokens."""
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must be >= 0, got {limit}.")
        if limit == 0:
            return
        seen = 0
        async for page in self.iterate_pages(
            "ListIdentifiers",
            metadata_prefix=metadata_prefix,
            from_=from_,
            until=until,
            oai_set=oai_set,
            limit=limit,
        ):
            for header in page.headers:
                yield header
                seen += 1
                if limit is not None and seen >= limit:
                    return

    # --- internals ------------------------------------------------------

    async def _fetch(self, verb: str, params: dict[str, str]) -> httpx.Response:
        """Send one OAI request.

        When ``error_status`` is set, a response with that status and an XML
        body comes back for parsing; the repository maps its OAI-PMH error
        codes to that status. Every other ``APIError`` (a rate limit, a 5xx,
        a network mapped error) raises unchanged; the caller must not parse
        an error status as OAI-PMH.
        """
        query: dict[str, str] = {"verb": verb, **params}
        try:
            return await self._client.request(
                "GET",
                self._endpoint,
                params=query,
                headers={"Accept": "application/xml, text/xml;q=0.9, */*;q=0.1"},
            )
        except APIError as error:
            if (
                self._error_status is not None
                and error.response is not None
                and error.response.status_code == self._error_status
            ):
                return error.response
            raise

    @staticmethod
    def _raise_for_error(
        root,
        error=None,
        response: httpx.Response | None = None,
    ) -> None:
        """Map an OAI error code to a bibliofabric exception.

        ``noRecordsMatch`` and ``noSetHierarchy`` never reach this method:
        the page methods answer an empty page for them. ``idDoesNotExist``
        raises ``NotFoundError``, ``badResumptionToken`` raises
        ``BadResumptionTokenError`` (the harvest is restartable),
        ``badArgument``, ``badVerb``, and ``cannotDisseminateFormat`` raise
        ``ConfigurationError``, and every other code raises
        ``OaiRequestError`` — an ``error`` element without a ``code``
        attribute included. Raised errors carry the ``request`` and
        ``response`` of the failed call.
        """
        wanted = error if error is not None else _error(root)
        if wanted is None:
            return
        context: dict[str, Any] = {
            "request": attached_request(response),
            "response": response,
        }
        if wanted.code in NOT_FOUND_ERROR_CODES:
            raise NotFoundError(
                f"The OAI repository reported {wanted.code}: {wanted.message}."
                if wanted.message
                else f"The OAI repository reported {wanted.code}.",
                **context,
            )
        if wanted.code in CONFIGURATION_ERROR_CODES:
            detail = (
                f"{wanted.code}: {wanted.message}" if wanted.message else wanted.code
            )
            raise ConfigurationError(
                f"The OAI repository rejected the request: {detail}.", **context
            )
        if wanted.code in RESTARTABLE_ERROR_CODES:
            raise BadResumptionTokenError(wanted.code, wanted.message, **context)
        raise OaiRequestError(wanted.code, wanted.message, **context)


def _list_params(
    metadata_prefix: str,
    *,
    from_: str | None,
    until: str | None,
    oai_set: str | None,
) -> dict[str, str]:
    """Collect the shared ``List*`` query parameters."""
    params = {"metadataPrefix": _prefix(metadata_prefix)}
    params.update(
        {
            name: value
            for name, value in (("from", from_), ("until", until), ("set", oai_set))
            if value is not None
        }
    )
    return params


def _prefix(metadata_prefix: str) -> str:
    wanted = metadata_prefix.strip()
    if not wanted:
        raise ConfigurationError("metadata_prefix must be a non-empty string.")
    return wanted


def _without_nones(**params: str | None) -> dict[str, str]:
    """Drop the ``None`` parameters of a keyword call."""
    return {name: value for name, value in params.items() if value is not None}


def _blank_token_is_none(token: str | None) -> str | None:
    """Return ``None`` for a blank token.

    OAI-PMH treats an empty ``resumptionToken`` element as "the list is
    complete", so a blank string must not travel as ``resumptionToken=``;
    the single-page methods request the first page instead.
    """
    return token if token is not None and token.strip() else None


__all__ = ["OaiPmhResource"]

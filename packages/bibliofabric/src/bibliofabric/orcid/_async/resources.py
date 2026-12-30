"""Resource clients for the ORCID Public API routes.

Paths are ``/{orcid}/{section}``, so every resource client overrides
:meth:`_item_path` to put the ORCID iD first. Section routes answer 404 when
the record has none of that kind, so the section readers turn a 404 into
``None`` by default.
"""

from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import Any, Literal, override
from urllib.parse import quote

import httpx
from pydantic import BaseModel

from bibliofabric import (
    BaseApiClient,
    Resource,
    unsupported_operation,
    validate_model,
)
from bibliofabric.concurrency import run_chunks
from bibliofabric.exceptions import (
    ConfigurationError,
    NotFoundError,
    ValidationError,
    attached_request,
)
from bibliofabric.ids import normalize_orcid
from bibliofabric.paging import Page

from ..dialect import (
    EXPANDED_SEARCH_MAX_ROWS,
    ORCID_ITEM_DIALECT,
    ORCID_SEARCH_DIALECT,
    PERSON_ITEM_KINDS,
    WORKS_BULK_MAX,
)
from ..models import (
    ActivitiesSummary,
    Addresses,
    AffiliationItem,
    Biography,
    DistinctionsSection,
    Education,
    EducationsSection,
    Emails,
    Employment,
    EmploymentsSection,
    ExpandedResult,
    ExternalIdentifier,
    ExternalIdentifiers,
    Funding,
    FundingsSection,
    InvitedPositionsSection,
    Keyword,
    Keywords,
    MembershipsSection,
    OrcidRecord,
    OtherName,
    OtherNames,
    PeerReview,
    PeerReviewsSection,
    Person,
    PersonAddress,
    PersonalDetails,
    QualificationsSection,
    ResearcherUrl,
    ResearcherUrls,
    ResearchResourcesSection,
    ServicesSection,
    SolrResult,
    Work,
    WorksSection,
)

#: The ``on_error`` values the search resources accept.
OnError = Literal["raise", "skip"]


async def _fetch_model[M: BaseModel](
    client: BaseApiClient,
    path: str,
    model: type[M],
    *,
    not_found_ok: bool = False,
) -> M | None:
    """Fetch one route and validate the body against ``model``."""
    try:
        response = await client.request("GET", path)
    except NotFoundError:
        if not_found_ok:
            return None
        raise
    body = client._parse_body(response)
    return validate_model(
        model, body, request=attached_request(response), response=response
    )


async def _fetch_required[M: BaseModel](
    client: BaseApiClient,
    path: str,
    model: type[M],
) -> M:
    """Fetch one route and validate the body; a 404 raises ``NotFoundError``."""
    response = await client.request("GET", path)
    body = client._parse_body(response)
    return validate_model(
        model, body, request=attached_request(response), response=response
    )


def _require_query(client: Resource[Any], query: str | None) -> str:
    """Return ``query``; raise when it is missing or blank."""
    if query is None or not query.strip():
        raise ConfigurationError(
            f"{type(client).__name__} requires a non-blank query string."
        )
    return query


def _payload_error(
    message: str,
    body: Any,
    response: httpx.Response,
    model_name: str,
) -> ValidationError:
    """Build a ``ValidationError`` for a body of unexpected shape."""
    return ValidationError(
        message,
        raw=body,
        error=ValueError(message),
        model_name=model_name,
        request=attached_request(response),
        response=response,
    )


class OrcidResource[E: BaseModel](Resource[E]):
    """Base client for ORCID resources: ORCID iD normalization and paths.

    Every route is bound to one ORCID iD or is a search, so ``batch_get()``
    has no upstream route and is disabled (``batch_size = 0``).
    """

    dialect = ORCID_ITEM_DIALECT
    suffix = ""
    batch_size = 0

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the hyphenated ORCID iD (URLs and compact forms accepted)."""
        return normalize_orcid(value)

    @override
    def _item_path(self, id: str | int) -> str:
        """Return ``/{orcid}/{suffix}`` for the record-bound route."""
        orcid = self._normalize_id(str(id))
        if not orcid:
            raise ConfigurationError(
                f"{type(self).__name__} requires a non-blank ORCID iD."
            )
        return f"{quote(orcid, safe='')}/{self.suffix}"

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when the record exists; 404 returns ``False``.

        Uses ``GET`` so the check does not depend on ``HEAD`` support.
        """
        try:
            await self.get(id)
        except NotFoundError:
            return False
        return True

    def _base(self, orcid: str) -> str:
        """Return the URL-encoded, normalized ORCID iD path segment."""
        normalized = self._normalize_id(orcid)
        if not normalized:
            raise ConfigurationError(
                f"{type(self).__name__} requires a non-blank ORCID iD."
            )
        return quote(normalized, safe="")


class _RecordView(OrcidResource[OrcidRecord]):
    """The record summary route (``/{orcid}/record``).

    Internal view of :class:`RecordsResource`; the route serves one
    record, so the inherited search operations have no upstream
    counterpart and raise ``ConfigurationError``.
    """

    model = OrcidRecord
    suffix = "record"

    search = unsupported_operation("search", use="records.get()")
    iterate = unsupported_operation("iterate", use="records.get()")
    collect = unsupported_operation("collect", use="records.get()")
    first = unsupported_operation("first", use="records.get()")
    count = unsupported_operation("count", use="records.get()")

    async def representation(self, orcid: str, accept: str = "application/xml") -> str:
        """Return the record in another representation as text.

        ``application/xml`` is served today; ``application/ld+json`` answers
        406 on the public API.
        """
        response = await self._client.request(
            "GET", self._item_path(orcid), headers={"Accept": accept}
        )
        return response.text


class PersonResource(OrcidResource[Person]):
    """Client for the person section and its sub-section routes.

    The routes serve one person, so the inherited search operations have no
    upstream counterpart and raise ``ConfigurationError``.
    """

    model = Person
    suffix = "person"

    search = unsupported_operation("search", use="client.person.get()")
    iterate = unsupported_operation("iterate", use="client.person.get()")
    collect = unsupported_operation("collect", use="client.person.get()")
    first = unsupported_operation("first", use="client.person.get()")
    count = unsupported_operation("count", use="client.person.get()")

    async def personal_details(self, orcid: str) -> PersonalDetails | None:
        """Fetch ``/{orcid}/personal-details``; ``None`` on a missing record."""
        return await _fetch_model(
            self._client,
            f"{self._base(orcid)}/personal-details",
            PersonalDetails,
            not_found_ok=True,
        )

    async def biography(self, orcid: str) -> Biography | None:
        """Fetch ``/{orcid}/biography``; ``None`` when the record has none."""
        return await _fetch_model(
            self._client,
            f"{self._base(orcid)}/biography",
            Biography,
            not_found_ok=True,
        )

    async def researcher_urls(self, orcid: str) -> ResearcherUrls | None:
        """Fetch ``/{orcid}/researcher-urls``."""
        return await _fetch_model(
            self._client,
            f"{self._base(orcid)}/researcher-urls",
            ResearcherUrls,
            not_found_ok=True,
        )

    async def emails(self, orcid: str) -> Emails | None:
        """Fetch ``/{orcid}/emails``; ``None`` when the record has none."""
        return await _fetch_model(
            self._client, f"{self._base(orcid)}/emails", Emails, not_found_ok=True
        )

    async def addresses(self, orcid: str) -> Addresses | None:
        """Fetch ``/{orcid}/address``."""
        return await _fetch_model(
            self._client, f"{self._base(orcid)}/address", Addresses, not_found_ok=True
        )

    async def keywords(self, orcid: str) -> Keywords | None:
        """Fetch ``/{orcid}/keywords``."""
        return await _fetch_model(
            self._client, f"{self._base(orcid)}/keywords", Keywords, not_found_ok=True
        )

    async def external_identifiers(self, orcid: str) -> ExternalIdentifiers | None:
        """Fetch ``/{orcid}/external-identifiers``."""
        return await _fetch_model(
            self._client,
            f"{self._base(orcid)}/external-identifiers",
            ExternalIdentifiers,
            not_found_ok=True,
        )

    async def other_names(self, orcid: str) -> OtherNames | None:
        """Fetch ``/{orcid}/other-names``."""
        return await _fetch_model(
            self._client,
            f"{self._base(orcid)}/other-names",
            OtherNames,
            not_found_ok=True,
        )

    async def item(
        self, orcid: str, kind: str, put_code: int
    ) -> Keyword | OtherName | PersonAddress | ResearcherUrl | ExternalIdentifier:
        """Fetch one person item as a typed model.

        ``kind`` is the route segment of the section: ``address``,
        ``keywords``, ``other-names``, ``researcher-urls``, or
        ``external-identifiers``. The section routes above return the same
        items in their lists.
        """
        models: dict[
            str,
            type[
                Keyword | OtherName | PersonAddress | ResearcherUrl | ExternalIdentifier
            ],
        ] = {
            "address": PersonAddress,
            "external-identifiers": ExternalIdentifier,
            "keywords": Keyword,
            "other-names": OtherName,
            "researcher-urls": ResearcherUrl,
        }
        if kind not in PERSON_ITEM_KINDS:
            raise ConfigurationError(
                f"kind must be one of {sorted(PERSON_ITEM_KINDS)}, got {kind!r}."
            )
        response = await self._client.request(
            "GET", f"{self._base(orcid)}/{kind}/{put_code}"
        )
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise _payload_error(
                f"ORCID answered a non-object body for {kind}.",
                body,
                response,
                models[kind].__name__,
            )
        return validate_model(
            models[kind],
            body,
            request=attached_request(response),
            response=response,
        )


class ActivitiesResource(OrcidResource[ActivitiesSummary]):
    """Client for the activities summary, its sections, and single items.

    Section readers return ``None`` when the record has none of that kind;
    the API answers 404 for such sections.

    The routes serve one record, so the inherited search operations have no
    upstream counterpart and raise ``ConfigurationError``.
    """

    model = ActivitiesSummary
    suffix = "activities"

    search = unsupported_operation("search", use="client.activities.get()")
    iterate = unsupported_operation("iterate", use="client.activities.get()")
    collect = unsupported_operation("collect", use="client.activities.get()")
    first = unsupported_operation("first", use="client.activities.get()")
    count = unsupported_operation("count", use="client.activities.get()")

    async def works(self, orcid: str) -> WorksSection | None:
        """Fetch ``/{orcid}/works``."""
        return await _fetch_model(
            self._client, f"{self._base(orcid)}/works", WorksSection, not_found_ok=True
        )

    async def educations(self, orcid: str) -> EducationsSection | None:
        """Fetch ``/{orcid}/educations``."""
        return await _fetch_model(
            self._client,
            f"{self._base(orcid)}/educations",
            EducationsSection,
            not_found_ok=True,
        )

    async def employments(self, orcid: str) -> EmploymentsSection | None:
        """Fetch ``/{orcid}/employments``."""
        return await _fetch_model(
            self._client,
            f"{self._base(orcid)}/employments",
            EmploymentsSection,
            not_found_ok=True,
        )

    async def fundings(self, orcid: str) -> FundingsSection | None:
        """Fetch ``/{orcid}/fundings``."""
        return await _fetch_model(
            self._client,
            f"{self._base(orcid)}/fundings",
            FundingsSection,
            not_found_ok=True,
        )

    async def peer_reviews(self, orcid: str) -> PeerReviewsSection | None:
        """Fetch ``/{orcid}/peer-reviews``."""
        return await _fetch_model(
            self._client,
            f"{self._base(orcid)}/peer-reviews",
            PeerReviewsSection,
            not_found_ok=True,
        )

    async def distinctions(self, orcid: str) -> DistinctionsSection | None:
        """Fetch ``/{orcid}/distinctions``."""
        return await _fetch_model(
            self._client,
            f"{self._base(orcid)}/distinctions",
            DistinctionsSection,
            not_found_ok=True,
        )

    async def invited_positions(self, orcid: str) -> InvitedPositionsSection | None:
        """Fetch ``/{orcid}/invited-positions``.

        The invitation-to-peer-review listing lives on
        ``/{orcid}/peer-reviews``; the activities summary names this section
        ``invited-positions``.
        """
        return await _fetch_model(
            self._client,
            f"{self._base(orcid)}/invited-positions",
            InvitedPositionsSection,
            not_found_ok=True,
        )

    async def memberships(self, orcid: str) -> MembershipsSection | None:
        """Fetch ``/{orcid}/memberships``."""
        return await _fetch_model(
            self._client,
            f"{self._base(orcid)}/memberships",
            MembershipsSection,
            not_found_ok=True,
        )

    async def qualifications(self, orcid: str) -> QualificationsSection | None:
        """Fetch ``/{orcid}/qualifications``."""
        return await _fetch_model(
            self._client,
            f"{self._base(orcid)}/qualifications",
            QualificationsSection,
            not_found_ok=True,
        )

    async def research_resources(self, orcid: str) -> ResearchResourcesSection | None:
        """Fetch ``/{orcid}/research-resources``."""
        return await _fetch_model(
            self._client,
            f"{self._base(orcid)}/research-resources",
            ResearchResourcesSection,
            not_found_ok=True,
        )

    async def services(self, orcid: str) -> ServicesSection | None:
        """Fetch ``/{orcid}/services``."""
        return await _fetch_model(
            self._client,
            f"{self._base(orcid)}/services",
            ServicesSection,
            not_found_ok=True,
        )

    async def work(self, orcid: str, put_code: int) -> Work:
        """Fetch one full work (``/{orcid}/work/{put-code}``)."""
        return await _fetch_required(
            self._client, f"{self._base(orcid)}/work/{put_code}", Work
        )

    async def works_bulk(
        self,
        orcid: str,
        put_codes: Sequence[int],
        *,
        concurrency: int | None = None,
    ) -> list[Work]:
        """Fetch full works by put code, up to 100 per request.

        Uses ``/{orcid}/works/{code},{code},...`` and splits longer lists
        into requests of 100. ``concurrency`` caps the chunks in flight for
        this call; ``None`` uses the client's configured ``max_concurrency``.
        ORCID answers an ``error`` entry for a put code it does not know;
        those codes are absent from the result. A ``work`` entry that is not
        an object raises ``ValidationError`` with the response attached.
        """
        for code in put_codes:
            if isinstance(code, bool):
                raise ConfigurationError(
                    f"{type(self).__name__}.works_bulk put codes must be int,"
                    f" got bool {code!r}."
                )
        codes = list(dict.fromkeys(int(code) for code in put_codes))
        chunks = [
            codes[start : start + WORKS_BULK_MAX]
            for start in range(0, len(codes), WORKS_BULK_MAX)
        ]

        async def fetch_chunk(chunk_codes: list[int]) -> list[Work]:
            chunk = ",".join(str(code) for code in chunk_codes)
            response = await self._client.request(
                "GET", f"{self._base(orcid)}/works/{chunk}"
            )
            body = self._client._parse_body(response)
            entries = body.get("bulk") if isinstance(body, dict) else None
            if not isinstance(entries, list):
                raise _payload_error(
                    "ORCID answered a works bulk without 'bulk'.",
                    body,
                    response,
                    "works bulk",
                )
            chunk_works: list[Work] = []
            for entry in entries:
                if isinstance(entry, dict) and "work" not in entry:
                    continue  # ORCID error envelope for a put code it does not know
                payload = entry.get("work") if isinstance(entry, dict) else entry
                chunk_works.append(
                    validate_model(
                        Work,
                        payload,
                        request=attached_request(response),
                        response=response,
                    )
                )
            return chunk_works

        chunk_results = await run_chunks(
            fetch_chunk,
            chunks,
            concurrency=concurrency,
            default_concurrency=self._client.settings.max_concurrency,
        )
        return [work for group in chunk_results for work in group]

    async def funding(self, orcid: str, put_code: int) -> Funding:
        """Fetch one full funding entry (``/{orcid}/funding/{put-code}``)."""
        return await _fetch_required(
            self._client, f"{self._base(orcid)}/funding/{put_code}", Funding
        )

    async def peer_review(self, orcid: str, put_code: int) -> PeerReview:
        """Fetch one full peer review (``/{orcid}/peer-review/{put-code}``)."""
        return await _fetch_required(
            self._client, f"{self._base(orcid)}/peer-review/{put_code}", PeerReview
        )

    async def affiliation_item(
        self, orcid: str, kind: str, put_code: int
    ) -> AffiliationItem:
        """Fetch one qualification, membership, service, or similar item.

        ``kind`` is the singular route segment (``qualification``,
        ``membership``, ``service``, ``distinction``, ``invited-position``,
        or ``research-resource``). These single-item routes share the
        affiliation shape, so one model covers them.
        """
        known = {
            "qualification",
            "membership",
            "service",
            "distinction",
            "invited-position",
            "research-resource",
        }
        if kind not in known:
            raise ConfigurationError(
                f"kind must be one of {sorted(known)}, got {kind!r}."
            )
        return await self._fetch_item(
            AffiliationItem, f"{self._base(orcid)}/{kind}/{put_code}"
        )

    async def education(self, orcid: str, put_code: int) -> Education:
        """Fetch one full education item (``/{orcid}/education/{put-code}``)."""
        return await self._fetch_item(
            Education, f"{self._base(orcid)}/education/{put_code}"
        )

    async def employment(self, orcid: str, put_code: int) -> Employment:
        """Fetch one full employment item (``/{orcid}/employment/{put-code}``)."""
        return await self._fetch_item(
            Employment, f"{self._base(orcid)}/employment/{put_code}"
        )

    async def representation(
        self, orcid: str, suffix: str, accept: str = "application/xml"
    ) -> str:
        """Return any route under the ORCID iD in another representation.

        For example ``representation(orcid, "work/1234")`` returns the work
        as XML text.
        """
        response = await self._client.request(
            "GET",
            f"{self._base(orcid)}/{suffix.lstrip('/')}",
            headers={"Accept": accept},
        )
        return response.text

    async def _fetch_item[M: BaseModel](self, model: type[M], path: str) -> M:
        """Fetch one single-item route and validate the body into ``model``."""
        response = await self._client.request("GET", path)
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise _payload_error(
                f"ORCID answered a non-object body for {path}.",
                body,
                response,
                model.__name__,
            )
        return validate_model(
            model, body, request=attached_request(response), response=response
        )


class _SolrSearchView(OrcidResource[SolrResult]):
    """The Solr-compatible search route (``/search``); see RecordsResource.

    The route answers the same Solr index with one ``orcid-identifier`` per
    result and pages with ``rows`` and ``start``. ``get()`` and ``exists()``
    have no single-item route and raise ``ConfigurationError``.
    """

    path = "search/"
    dialect = ORCID_SEARCH_DIALECT
    model = SolrResult

    get = unsupported_operation("get", use="records.search()")
    exists = unsupported_operation("exists", use="records.search()")

    @override
    async def search(
        self,
        filters: BaseModel | Any | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Any | None = None,
    ) -> Page[SolrResult]:
        """Fetch one page of Solr search results (``query`` required)."""
        _require_query(self, query)
        return await super().search(
            filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    @override
    def iterate(
        self,
        filters: BaseModel | Any | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Any | None = None,
    ) -> AsyncIterator[SolrResult]:
        """Iterate over Solr search results (``query`` required)."""
        _require_query(self, query)
        return super().iterate(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            limit=limit,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=params,
        )

    @override
    async def count(
        self,
        filters: BaseModel | Any | None = None,
        *,
        query: str | None = None,
        params: Any | None = None,
    ) -> int:
        """Count Solr search results (``query`` required)."""
        _require_query(self, query)
        return await super().count(filters, query=query, params=params)


class _ExpandedSearchView(OrcidResource[ExpandedResult]):
    """The expanded search routes; see RecordsResource.

    ``/expanded-search`` answers an expanded profile per result (names,
    emails, institutions) with the same ``rows``/``start`` paging as the
    Solr route; ``/csv-search`` answers the same index as CSV. ``get()``
    and ``exists()`` have no single-item route and raise
    ``ConfigurationError``.
    """

    path = "expanded-search/"
    dialect = ORCID_SEARCH_DIALECT
    model = ExpandedResult

    get = unsupported_operation("get", use="records.expanded_search()")
    exists = unsupported_operation("exists", use="records.expanded_search()")

    @override
    async def search(
        self,
        filters: BaseModel | Any | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Any | None = None,
    ) -> Page[ExpandedResult]:
        """Fetch one page of expanded search results (``query`` required)."""
        _require_query(self, query)
        return await super().search(
            filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    @override
    def iterate(
        self,
        filters: BaseModel | Any | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Any | None = None,
    ) -> AsyncIterator[ExpandedResult]:
        """Iterate over expanded search results (``query`` required)."""
        _require_query(self, query)
        return super().iterate(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            limit=limit,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=params,
        )

    @override
    async def count(
        self,
        filters: BaseModel | Any | None = None,
        *,
        query: str | None = None,
        params: Any | None = None,
    ) -> int:
        """Count expanded search results (``query`` required)."""
        _require_query(self, query)
        return await super().count(filters, query=query, params=params)

    async def csv(
        self,
        query: str,
        *,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        offset: int | None = None,
    ) -> str:
        """Return one page of the CSV search (``/csv-search``) as text.

        The route searches the same index as the expanded search and
        answers CSV with a header row. ``select`` picks the columns (the
        ``fl`` parameter, for example ``["orcid", "given-names",
        "family-name"]``); without it ORCID answers its nine default
        columns. ``page_size`` above
        :data:`~bibliofabric.orcid.dialect.EXPANDED_SEARCH_MAX_ROWS` (100)
        raises ``ConfigurationError``, because a larger page makes Solr
        fail with HTTP 500.
        """
        query = _require_query(self, query)
        if page_size is not None and page_size > EXPANDED_SEARCH_MAX_ROWS:
            raise ConfigurationError(
                f"page_size above {EXPANDED_SEARCH_MAX_ROWS} makes the ORCID "
                f"CSV search fail with HTTP 500, got {page_size}."
            )
        params: dict[str, Any] = {"q": query}
        if select:
            params["fl"] = ",".join(select)
        if page_size is not None:
            params["rows"] = page_size
        if offset is not None:
            params["start"] = offset
        response = await self._client.request(
            "GET", "csv-search/", params=params, headers={"Accept": "text/csv"}
        )
        return response.text


class RecordsResource:
    """The record of one ORCID iD and the two search routes.

    ``get()``, ``exists()``, and ``representation()`` read the record
    summary (``/{orcid}/record``). ``search()``, ``iterate()``,
    ``collect()``, ``first()``, and ``count()`` run the Solr-compatible
    search (``/search``), which answers one
    :class:`~bibliofabric.orcid.models.SolrResult` per hit.
    ``expanded_search()`` and ``iterate_expanded()`` run the expanded
    search (``/expanded-search``), which answers an
    :class:`~bibliofabric.orcid.models.ExpandedResult` with profile fields
    per hit, and ``csv()`` returns one page of the CSV search as text.
    Every search entry point requires a non-blank ``query``.
    """

    def __init__(self, client: BaseApiClient) -> None:
        self._record = _RecordView(client)
        self._solr = _SolrSearchView(client)
        self._expanded = _ExpandedSearchView(client)

    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> OrcidRecord:
        """Fetch the record summary of one ORCID iD (``/{orcid}/record``).

        404 raises :class:`bibliofabric.exceptions.NotFoundError`.
        """
        return await self._record.get(id, select=select, params=params)

    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when the record exists; 404 returns ``False``."""
        return await self._record.exists(id)

    async def representation(self, orcid: str, accept: str = "application/xml") -> str:
        """Return the record in another representation as text.

        ``application/xml`` is served today; ``application/ld+json`` answers
        406 on the public API.
        """
        return await self._record.representation(orcid, accept)

    async def search(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[SolrResult]:
        """Fetch one page of Solr search results (``query`` required)."""
        return await self._solr.search(
            filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    def iterate(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[SolrResult]:
        """Iterate over Solr search results (``query`` required)."""
        return self._solr.iterate(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            limit=limit,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=params,
        )

    async def collect(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> list[SolrResult]:
        """Collect all Solr search results into a list (``query`` required)."""
        return await self._solr.collect(
            filters,
            limit=limit,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=params,
        )

    async def first(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int = 1,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> SolrResult | None:
        """Return the first Solr search result, or ``None`` (``query`` required)."""
        return await self._solr.first(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def count(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> int:
        """Count the Solr search results (``query`` required)."""
        return await self._solr.count(filters, query=query, params=params)

    async def expanded_search(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[ExpandedResult]:
        """Fetch one page of expanded search results (``query`` required)."""
        return await self._expanded.search(
            filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    def iterate_expanded(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[ExpandedResult]:
        """Iterate over expanded search results (``query`` required)."""
        return self._expanded.iterate(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            limit=limit,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=params,
        )

    async def csv(
        self,
        query: str,
        *,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        offset: int | None = None,
    ) -> str:
        """Return one page of the CSV search (``/csv-search``) as text.

        ``select`` picks the columns (the ``fl`` parameter); ``page_size``
        is capped at 100 and ``offset`` is the zero-based start row. A
        ``page_size`` above 100 raises ``ConfigurationError``.
        """
        return await self._expanded.csv(
            query, select=select, page_size=page_size, offset=offset
        )


__all__ = [
    "ActivitiesResource",
    "OrcidResource",
    "PersonResource",
    "RecordsResource",
]

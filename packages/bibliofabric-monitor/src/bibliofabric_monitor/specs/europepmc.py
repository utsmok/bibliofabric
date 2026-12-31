"""The Europe PMC conformance battery and targeted probes."""

import json
import re
from collections.abc import Mapping
from typing import Any

from bibliofabric.europepmc import EuropePmcClient
from bibliofabric.europepmc.config import EuropePmcSettings
from bibliofabric_monitor.classify import ClientOutcome
from bibliofabric_monitor.spec import (
    LOUD_REJECTION_STATUSES,
    ApiBattery,
    AuthResult,
    BatteryCase,
    ClientObservation,
    ErrorConvention,
    Observation,
    Probe,
    ProbeContext,
    Req,
    TargetedProbe,
    status_unobserved,
)
from bibliofabric_monitor.transport import RecordedResponse

BASE_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest"

#: Ordinary-success status for descriptive checks.
HTTP_OK = 200
SEARCH = f"{BASE_URL}/search"

#: Europe PMC documents 1000 as the pageSize maximum; larger values answer
#: a 200 body with errCode 404 (live, 2026-12-06).
DOCUMENTED_PAGE_SIZE_MAX = 1000

#: A two-hit query so the cursorMark walk reaches exhaustion within a few steps.
CURSOR_WALK_QUERY = "EXT_ID:23903748 OR EXT_ID:24000000"


def _auth(credentials: Mapping[str, str]) -> AuthResult | None:  # noqa: ARG001
    """Europe PMC is open; the descriptive User-Agent carries the contact."""
    return None


def _body(response: RecordedResponse) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    value = _body(response).get("hitCount")
    return value if isinstance(value, int) else None


def _ids(response: RecordedResponse) -> list[str]:
    results = _body(response).get("resultList", {}).get("result", [])
    return [
        f"{item.get('source', '')}:{item['id']}"
        for item in (results if isinstance(results, list) else [])
        if isinstance(item, dict) and item.get("id")
    ]


def _native_error(response: RecordedResponse) -> str | None:
    body = _body(response)
    code = body.get("errCode")
    if code is None:
        return None
    message = body.get("errMsg", "")
    return f"errCode {code}: {message}"


def _echoed_page_size(response: RecordedResponse) -> int | None:
    request = _body(response).get("request", {})
    value = request.get("pageSize") if isinstance(request, dict) else None
    return value if isinstance(value, int) else None


def _has_next_link(response: RecordedResponse) -> bool:
    return _body(response).get("nextCursorMark") is not None


def _client(credentials: Mapping[str, str]) -> EuropePmcClient:
    return EuropePmcClient(EuropePmcSettings(_env_file=None))


async def _search_page(
    context: ProbeContext, note: str, query: str, **kwargs: Any
) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.articles.search(query=query, **kwargs)
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[f"{r.source}:{r.id}" for r in page.results[:10] if r.id],
        note=note,
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    return await _search_page(
        context,
        "articles.search(query='PUB_YEAR:abcdefgh', page_size=1)",
        "PUB_YEAR:abcdefgh",
        page_size=1,
    )


async def _p2_client(context: ProbeContext) -> ClientObservation:
    return await _search_page(
        context,
        "articles.search(query='malaria AND PUB_YAER:2020', page_size=1)",
        "malaria AND PUB_YAER:2020",
        page_size=1,
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    return await _search_page(
        context,
        "articles.search(query='malaria', page_size=10000)",
        "malaria",
        page_size=10000,
    )


async def _p4_client(context: ProbeContext) -> ClientObservation:
    return await _search_page(
        context,
        "articles.search(query='malaria', page=10000, page_size=25)",
        "malaria",
        page=10000,
        page_size=25,
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        article = await client.articles.get("MED:99999999")
    return ClientObservation(
        count=1, ids=[f"MED:{article.id}"], note="articles.get('MED:99999999')"
    )


async def _cursor_raw(context: ProbeContext) -> Observation:
    """Follow cursorMark tokens until they repeat or the budget ends."""
    details: dict[str, Any] = {}
    token: str | None = "*"
    previous_ids: list[str] | None = None
    for step in range(8):
        outcome = await context.client.send(
            "europepmc.cursor-repeat.raw",
            Req(
                url=SEARCH,
                params={
                    "query": CURSOR_WALK_QUERY,
                    "format": "json",
                    "pageSize": "1",
                    "cursorMark": token,
                },
            ),
        )
        if outcome.problem is not None or outcome.response is None:
            details["problem"] = outcome.problem or "transport_error"
            return Observation(reproduced=None, details=details)
        if outcome.response.status_code != HTTP_OK:
            details["status"] = outcome.response.status_code
            return Observation(reproduced=None, details=details)
        body = _body(outcome.response)
        ids = _ids(outcome.response)
        next_token = body.get("nextCursorMark")
        details[f"step{step}"] = {
            "cursor": token,
            "next": next_token,
            "ids": ids,
            "status": outcome.response.status_code,
        }
        if previous_ids is not None and next_token == token:
            return Observation(reproduced=True, details=details)
        previous_ids = ids
        if next_token is None or next_token == token:
            # The server ended cursor paging without repeating the token.
            return Observation(reproduced=False, details=details)
        token = next_token
    details["exhausted_budget"] = True
    return Observation(reproduced=None, details=details)


_BOOK_XML_MESSAGE_RE = re.compile(r"<(?:[A-Za-z_][\w.-]*:)?message(?:\s[^>]*)?>")
_BOOK_XML_NOT_OA_RE = re.compile(r"<isOpenAccess>\s*N\s*</isOpenAccess>")


async def _book_xml_raw(context: ProbeContext) -> Observation:
    outcome = await context.client.send(
        "europepmc.bookxml-200-message.raw",
        Req(url=f"{BASE_URL}/NBK32884/bookXML", headers={"Accept": "application/xml"}),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    details: dict[str, Any] = {
        "status": status,
        "content_type": outcome.response.headers.get("content-type"),
    }
    if status == HTTP_OK:
        body = outcome.response.text()
        has_wrapper = bool(
            _BOOK_XML_MESSAGE_RE.search(body) or _BOOK_XML_NOT_OA_RE.search(body)
        )
        details["has_wrapper"] = has_wrapper
        return Observation(reproduced=has_wrapper, details=details)
    if status in LOUD_REJECTION_STATUSES:
        return Observation(reproduced=False, details=details)
    return Observation(reproduced=None, details=details)


async def _book_xml_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        document = await client.articles.book_xml("NBK32884")
    return ClientObservation(
        count=1, ids=["NBK32884"], note=f"book_xml returned {len(document.xml)} chars"
    )


def _grist(url: str) -> Req:
    return Req(url=url, headers={"Accept": "application/json"})


GRIST_PLAIN = (
    "https://www.ebi.ac.uk/europepmc/GristAPI/rest/get/query=malaria&format=json"
)
GRIST_PAGESIZE = (
    "https://www.ebi.ac.uk/europepmc/GristAPI/rest/get/"
    "query=pageSize%3D2malaria&format=json"
)
GRIST_FIELD = (
    "https://www.ebi.ac.uk/europepmc/GristAPI/rest/get/"
    "query=ga:Wellcome%20Trust&format=json"
)


def _grist_hit_count(response: RecordedResponse) -> int | None:
    try:
        value = response.json().get("HitCount")
    except ValueError:
        return None
    return int(value) if isinstance(value, str) and value.isdigit() else None


async def _grist_pagesize_raw(context: ProbeContext) -> Observation:
    details: dict[str, Any] = {}
    counts: dict[str, int | None] = {}
    statuses: dict[str, int] = {}
    for label, request in (
        ("plain", _grist(GRIST_PLAIN)),
        ("size", _grist(GRIST_PAGESIZE)),
    ):
        outcome = await context.client.send(
            f"europepmc.grist-pagesize.raw.{label}", request
        )
        if outcome.response is None:
            details["problem"] = outcome.problem or "transport_error"
            return Observation(reproduced=None, details=details)
        counts[label] = _grist_hit_count(outcome.response)
        statuses[label] = outcome.response.status_code
    details["statuses"] = statuses
    for label, status in statuses.items():
        if status != HTTP_OK:
            details["problem"] = f"http_{status}_{label}"
            return Observation(reproduced=None, details=details)
    if counts.get("plain") is None or counts.get("size") is None:
        details["problem"] = "unreadable_count"
        return Observation(reproduced=None, details=details)
    echoed = counts["plain"] != counts["size"]
    return Observation(
        reproduced=echoed,
        details={**details, "counts": counts, "count": counts.get("size")},
    )


async def _grist_pagesize_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.grants.search("pageSize=2malaria")
    return ClientObservation(
        count=page.total, note="grants.search('pageSize=2malaria')"
    )


async def _grant_field_raw(context: ProbeContext) -> Observation:
    details: dict[str, Any] = {}
    counts: dict[str, int | None] = {}
    statuses: dict[str, int] = {}
    for label, request in (
        ("field", _grist(GRIST_FIELD)),
        ("plain", _grist(GRIST_PLAIN)),
    ):
        outcome = await context.client.send(
            f"europepmc.grant-field-zero.raw.{label}", request
        )
        if outcome.response is None:
            details["problem"] = outcome.problem or "transport_error"
            return Observation(reproduced=None, details=details)
        counts[label] = _grist_hit_count(outcome.response)
        statuses[label] = outcome.response.status_code
    details["statuses"] = statuses
    for label, status in statuses.items():
        if status != HTTP_OK:
            details["problem"] = f"http_{status}_{label}"
            return Observation(reproduced=None, details=details)
    field_count = counts.get("field")
    plain_count = counts.get("plain")
    if field_count is None or plain_count is None:
        details["problem"] = "unreadable_count"
        return Observation(reproduced=None, details=details)
    return Observation(
        reproduced=field_count == 0 and plain_count > 0,
        details={**details, "counts": counts, "count": field_count},
    )


async def _grant_field_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.grants.search("ga:Wellcome Trust")
    return ClientObservation(
        count=page.total, note="grants.search('ga:Wellcome Trust')"
    )


async def _grist_duplicates_raw(context: ProbeContext) -> Observation:
    outcome = await context.client.send(
        "europepmc.grist-page-duplicates.raw",
        Req(url=f"{GRIST_PLAIN}&page=1", headers={"Accept": "application/json"}),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    try:
        records = outcome.response.json().get("RecordList", {}).get("Record") or []
    except ValueError:
        return Observation(reproduced=None, details={"problem": "unparseable_json"})
    # Grant records carry no single id field, so the whole record is the identity.
    grant_ids = [json.dumps(r, sort_keys=True) for r in records if isinstance(r, dict)]
    duplicates = len(grant_ids) - len(set(grant_ids))
    return Observation(
        reproduced=bool(duplicates > 0) if grant_ids else None,
        details={"records": len(grant_ids), "duplicate_ids": duplicates},
    )


async def _unknown_source_raw(context: ProbeContext) -> Observation:
    outcome = await context.client.send(
        "europepmc.article-unknown-source.raw",
        Req(url=f"{BASE_URL}/article/XXX/123", params={"format": "json"}),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    try:
        parsed = outcome.response.json()
    except ValueError:
        parsed = None
    err_code = parsed.get("errCode") if isinstance(parsed, dict) else None
    details = {"status": status, "errCode": err_code}
    if status in LOUD_REJECTION_STATUSES:
        # The unknown source is refused loudly, so the defect is absent.
        return Observation(reproduced=False, details=details)
    if status_unobserved(status):
        return Observation(reproduced=None, details=details)
    if not isinstance(parsed, dict):
        return Observation(
            reproduced=None, details={**details, "problem": "unreadable_body"}
        )
    return Observation(
        reproduced=status == HTTP_OK and err_code is not None, details=details
    )


async def _unknown_source_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        article = await client.articles.get("XXX:123")
    return ClientObservation(count=1, ids=[f"{article.source}:{article.id}"], note=None)


BATTERY = ApiBattery(
    api="europepmc",
    error_convention=ErrorConvention.AD_HOC_BODY,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=_auth,
    min_interval=1.0,
    license_allows_excerpt=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=SEARCH,
                params={
                    "query": "PUB_YEAR:abcdefgh",
                    "format": "json",
                    "pageSize": "1",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=SEARCH,
                    params={"query": "malaria", "format": "json", "pageSize": "1"},
                )
            },
            client_call=_p1_client,
            notes="Invalid value for a typed field (PUB_YEAR is an int); live answers "
            "200 with hitCount 0.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=SEARCH,
                params={
                    "query": "malaria AND PUB_YAER:2020",
                    "format": "json",
                    "pageSize": "1",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=SEARCH,
                    params={"query": "malaria", "format": "json", "pageSize": "1"},
                ),
                "filtered": Req(
                    url=SEARCH,
                    params={
                        "query": "malaria AND PUB_YEAR:2020",
                        "format": "json",
                        "pageSize": "1",
                    },
                ),
            },
            client_call=_p2_client,
            notes="Typo of a real query field; the misspelt field reaches Solr inside "
            "the query string.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=SEARCH,
                params={"query": "malaria", "format": "json", "pageSize": "10000"},
            ),
            requested_size=10000,
            documented_max=DOCUMENTED_PAGE_SIZE_MAX,
            client_call=_p3_client,
            notes="Ten times the documented pageSize maximum. The quirk page records "
            "an HTTP 404 answer; live answers 200 with errCode 404 in the body.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=SEARCH,
                params={
                    "query": "malaria",
                    "format": "json",
                    "page": "10000",
                    "pageSize": "25",
                },
            ),
            baselines={
                "first_page": Req(
                    url=SEARCH,
                    params={
                        "query": "malaria",
                        "format": "json",
                        "page": "1",
                        "pageSize": "25",
                    },
                )
            },
            requested_size=25,
            documented_max=25,
            client_call=_p4_client,
            notes="Deep page via the page parameter (offset 249,975); Europe PMC "
            "documents no paging window, so the probe measures whether the deep "
            "page still returns that page's records.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=f"{BASE_URL}/article/MED/99999999", params={"format": "json"}
            ),
            client_call=_p5_client,
            notes="Syntactically valid unassigned PMID on the by-id article route.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=SEARCH,
                params={"query": "malaria", "format": "json", "pageSize": "1"},
            ),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="europepmc.cursor-repeat",
        api="europepmc",
        item_ids=["europepmc-02"],
        description=(
            "nextCursorMark repeats unchanged once the result list is exhausted, so a "
            "follower of the token re-fetches the final page forever."
        ),
        expected_upstream_defect=None,
        raw=_cursor_raw,
        client=None,
        repeats=1,
    ),
    TargetedProbe(
        probe_id="europepmc.bookxml-200-message",
        api="europepmc",
        item_ids=["europepmc-05"],
        description=(
            "bookXML answers HTTP 200 with a wrapper carrying a message element and "
            "isOpenAccess N for a book without open-access XML."
        ),
        expected_upstream_defect=None,
        raw=_book_xml_raw,
        client=_book_xml_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="europepmc.grist-pagesize-concat",
        api="europepmc",
        item_ids=["europepmc-15"],
        description=(
            "A pageSize parameter is concatenated into the Grist query text; the route "
            "has no page size."
        ),
        expected_upstream_defect=(
            "The stray parameter silently changes the matched set: the echoed Query "
            "carries pageSize=2 and the hit count differs from the plain query."
        ),
        raw=_grist_pagesize_raw,
        client=_grist_pagesize_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
    TargetedProbe(
        probe_id="europepmc.grant-field-zero",
        api="europepmc",
        item_ids=["europepmc-17"],
        description=(
            "The grants API documentation suggests ga:<funder> field queries; they "
            "answer HitCount 0 while free-text queries match."
        ),
        expected_upstream_defect=(
            "ga:Wellcome Trust answers HitCount 0 with HTTP 200 while query=malaria "
            "answers a positive count."
        ),
        raw=_grant_field_raw,
        client=_grant_field_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
    TargetedProbe(
        probe_id="europepmc.grist-page-duplicates",
        api="europepmc",
        item_ids=["europepmc-18"],
        description=(
            "Grist pages repeat grant records inside a page; a malaria page can carry "
            "one grant id several times."
        ),
        expected_upstream_defect=(
            "The RecordList of one page contains the same grant id more than once."
        ),
        raw=_grist_duplicates_raw,
        client=None,
        repeats=1,
    ),
    TargetedProbe(
        probe_id="europepmc.article-unknown-source",
        api="europepmc",
        item_ids=["europepmc-20"],
        description=(
            "An unknown source code answers HTTP 200 with an errCode/errMsg payload "
            "instead of an error status."
        ),
        expected_upstream_defect=(
            "/article/XXX:123 answers 200 whose body carries errCode and errMsg, so a "
            "status-only consumer records an empty result as the answer."
        ),
        raw=_unknown_source_raw,
        client=_unknown_source_client,
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
    ),
]

"""The Semantic Scholar Academic Graph conformance battery and probes.

The battery and probes run keyless. The API key configured in ``.env``
answers HTTP 403 (inactive key) on every route as of 2026-12-06, so sending
it would turn every request into a 403 that the classifier reads as a
conformant rejection; the anonymous shared pool answers 200 often enough to
measure the real contract. When a live key exists, restore header auth by
returning ``AuthResult(headers={"x-api-key": key})`` here and pass the key
to ``SemanticScholarSettings`` in ``_client``. Requests are paced to one
per second, the guaranteed rate for the introductory key tier.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.semanticscholar import SemanticScholarClient
from bibliofabric.semanticscholar.config import SemanticScholarSettings
from bibliofabric.semanticscholar.filters import PaperSearchFilters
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
)
from bibliofabric_monitor.transport import RecordedResponse

BASE_URL = "https://api.semanticscholar.org/graph/v1"
HTTP_OK = 200
SEARCH = f"{BASE_URL}/paper/search"
BULK = f"{BASE_URL}/paper/search/bulk"

#: The documented /paper/search limit maximum is 100.
DOCUMENTED_LIMIT_MAX = 100
#: offset + limit may not reach 10,000 on the relevance-search route.
SEARCH_WINDOW = 10000

#: A broad bulk-search query so the token walk spans several pages.
BULK_QUERY = "malaria"

#: A paper with far more citations than the 10,000-edge window.
CITATIONS_DOI = "DOI:10.1038/s41586-020-2649-2"

#: The boundary walk serves this many edges per page ...
WALK_PAGE_LIMIT = 1000
#: ... and stops after this many pages, enough to cross the window and
#: request the page that starts at or just past the 10,000-edge boundary.
WALK_PAGE_CAP = SEARCH_WINDOW // WALK_PAGE_LIMIT + 2


def _auth(credentials: Mapping[str, str]) -> AuthResult | None:  # noqa: ARG001
    """Keyless; see the module docstring for the inactive-key decision."""
    return None


def _body(response: RecordedResponse) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    body = _body(response)
    total = body.get("total")
    if isinstance(total, int):
        return total
    data = body.get("data")
    return len(data) if isinstance(data, list) else None


def _ids(response: RecordedResponse) -> list[str]:
    data = _body(response).get("data", [])
    if not isinstance(data, list):
        return []
    return [
        str(r.get("paperId")) for r in data if isinstance(r, dict) and r.get("paperId")
    ]


def _native_error(response: RecordedResponse) -> None:  # noqa: RET501 - extractor contract needs a callable
    """Semantic Scholar reports errors by status (404/400 JSON bodies)."""
    return


def _echoed_page_size(response: RecordedResponse) -> None:  # noqa: RET501 - extractor contract needs a callable
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return _body(response).get("next") is not None


def _client(credentials: Mapping[str, str]) -> SemanticScholarClient:  # noqa: ARG001
    return SemanticScholarClient(SemanticScholarSettings(api_key=None, _env_file=None))


async def _search_page(
    context: ProbeContext, note: str, **kwargs: Any
) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.papers.search(**kwargs)
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(r.paper_id) for r in page.results[:10] if r.paper_id],
        note=note,
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    filters = PaperSearchFilters(year="abcd")
    return await _search_page(
        context,
        "papers.search(query='malaria', filters=year='abcd', limit=1)",
        query="malaria",
        filters=filters,
        page_size=1,
    )


async def _p2_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.papers.search(
            query="malaria", page_size=1, params={"yaer": "2024"}
        )
    return ClientObservation(
        count=page.total,
        ids=[str(r.paper_id) for r in page.results[:10] if r.paper_id],
        note="papers.search with misspelt yaer parameter",
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    return await _search_page(
        context,
        "papers.search(query='malaria', limit=1000)",
        query="malaria",
        page_size=1000,
    )


async def _p4_client(context: ProbeContext) -> ClientObservation:
    return await _search_page(
        context,
        "papers.search(query='malaria', offset=10000, limit=1)",
        query="malaria",
        page_size=1,
        params={"offset": "10000"},
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        paper = await client.papers.get("DOI:10.9999/zzzz-nonexistent")
    return ClientObservation(
        count=1, ids=[str(paper.paper_id)], note="papers.get(missing DOI)"
    )


async def _bulk_token_raw(context: ProbeContext) -> Observation:
    """Walk bulk-search tokens and look for a token that repeats."""
    details: dict[str, Any] = {}
    token: str | None = None
    seen: dict[str, int] = {}
    for step in range(4):
        params: dict[str, str] = {"query": BULK_QUERY, "fields": "paperId"}
        if token is not None:
            params["token"] = token
        outcome = await context.client.send(
            "semanticscholar.bulk-token-repeat.raw", Req(url=BULK, params=params)
        )
        if outcome.response is None:
            details["problem"] = outcome.problem or "transport_error"
            return Observation(reproduced=None, details=details)
        status = outcome.response.status_code
        body = _body(outcome.response)
        token = body.get("token")
        details[f"page{step}"] = {
            "status": status,
            "rows": len(body.get("data") or []),
            "token_tail": str(token)[-12:] if token else None,
        }
        if status != HTTP_OK:
            return Observation(reproduced=None, details=details)
        if token is None:
            return Observation(reproduced=False, details=details)
        seen[token] = seen.get(token, 0) + 1
        if seen[token] > 1:
            return Observation(reproduced=True, details=details)
    return Observation(reproduced=False, details=details)


async def _bulk_token_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        first = await client.papers.bulk_search(query=BULK_QUERY)
        token = first.next_cursor
        note = "bulk_search page 1"
        if token is not None:
            second = await client.papers.bulk_search(query=BULK_QUERY, token=token)
            note = (
                "bulk_search token repeated"
                if second.next_cursor == token
                else "bulk_search page 2 token differs"
            )
            token = second.next_cursor
    return ClientObservation(count=first.total, ids=[], note=note)


async def _citations_window_raw(context: ProbeContext) -> Observation:
    """Walk the citations pages and observe what happens at 10,000 edges.

    The walk follows the observed ``next`` offsets; the verdict rests only
    on what the API answers at and past the 10,000-edge boundary, never on
    the walk's own request budget.
    """
    details: dict[str, Any] = {}
    outcome = await context.client.send(
        "semanticscholar.citations-window.raw.record",
        Req(
            url=f"{BASE_URL}/paper/{CITATIONS_DOI}",
            params={"fields": "citationCount"},
        ),
    )
    if outcome.problem is not None or outcome.response is None:
        return Observation(
            reproduced=None,
            details={"problem": outcome.problem or "transport_error"},
        )
    if outcome.response.status_code != HTTP_OK:
        return Observation(
            reproduced=None,
            details={"status": outcome.response.status_code},
        )
    raw_count = _body(outcome.response).get("citationCount")
    citation_count: int | None = None
    if raw_count is not None:
        try:
            citation_count = int(raw_count)
        except ValueError:
            citation_count = None
    if citation_count is None or citation_count <= SEARCH_WINDOW:
        problem = (
            "unreadable_citation_count"
            if citation_count is None
            else "paper_below_window"
        )
        return Observation(
            reproduced=None,
            details={"citationCount": raw_count, "problem": problem},
        )
    details["citationCount"] = citation_count
    edges = 0
    offset = 0
    crossed = False  # a page starting at offset >= SEARCH_WINDOW was requested
    for _page in range(WALK_PAGE_CAP):
        outcome = await context.client.send(
            "semanticscholar.citations-window.raw.walk",
            Req(
                url=f"{BASE_URL}/paper/{CITATIONS_DOI}/citations",
                params={"limit": str(WALK_PAGE_LIMIT), "offset": str(offset)},
            ),
        )
        if outcome.problem is not None or outcome.response is None:
            details["problem"] = outcome.problem or "transport_error"
            return Observation(reproduced=None, details=details)
        status = outcome.response.status_code
        if offset >= SEARCH_WINDOW:
            crossed = True
        if status != HTTP_OK:
            if crossed and status in LOUD_REJECTION_STATUSES:
                # The boundary request is refused loudly; the coded defect
                # ends without any error, so the defect is absent.
                details["boundary_status"] = status
                return Observation(reproduced=False, details=details)
            details["status"] = status
            return Observation(reproduced=None, details=details)
        body = _body(outcome.response)
        if not isinstance(body.get("data"), list):
            details["problem"] = "unreadable_body"
            return Observation(reproduced=None, details=details)
        rows = body["data"]
        edges += len(rows)
        next_offset = body.get("next")
        if next_offset is not None:
            try:
                offset = int(next_offset)
            except (TypeError, ValueError):
                details["problem"] = "unreadable_next"
                return Observation(reproduced=None, details=details)
        if not rows or next_offset is None:
            # The walk ended: either the edge budget ran out or next vanished.
            break
    details["reachable_edges"] = edges
    details["crossed_boundary"] = crossed
    served_everything = not crossed and citation_count <= edges
    if edges > SEARCH_WINDOW or served_everything:
        # The API served more than the coded window, or the whole graph:
        # nothing is silently truncated.
        return Observation(reproduced=False, details=details)
    # The walk ended at or below the window while citationCount claims more:
    # next simply ends, with no error. That matches the coded behaviour.
    return Observation(reproduced=True, details=details)


BATTERY = ApiBattery(
    api="semanticscholar",
    error_convention=ErrorConvention.HTTP_STATUS,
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
                params={"query": "malaria", "year": "abcd", "limit": "1"},
            ),
            baselines={
                "unfiltered": Req(url=SEARCH, params={"query": "malaria", "limit": "1"})
            },
            client_call=_p1_client,
            notes="Invalid value for a typed filter (year is a year or range); the "
            "anonymous pool answers 429 often, which classifies as inconclusive.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=SEARCH, params={"query": "malaria", "yaer": "2024", "limit": "1"}
            ),
            baselines={
                "unfiltered": Req(
                    url=SEARCH, params={"query": "malaria", "limit": "1"}
                ),
                "filtered": Req(
                    url=SEARCH,
                    params={"query": "malaria", "year": "2024", "limit": "1"},
                ),
            },
            client_call=_p2_client,
            notes="Typo of the real year filter key.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=SEARCH, params={"query": "malaria", "limit": "1000"}),
            requested_size=1000,
            documented_max=DOCUMENTED_LIMIT_MAX,
            client_call=_p3_client,
            notes="Ten times the documented limit maximum of 100.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=SEARCH, params={"query": "malaria", "offset": "10000", "limit": "1"}
            ),
            baselines={
                "first_page": Req(
                    url=SEARCH, params={"query": "malaria", "offset": "0", "limit": "1"}
                ),
                "last_in_window_page": Req(
                    url=SEARCH,
                    params={"query": "malaria", "offset": "9979", "limit": "20"},
                ),
            },
            requested_size=1,
            documented_max=1,
            window=SEARCH_WINDOW,
            client_call=_p4_client,
            notes="offset + limit reaches the documented 10,000 cap on the "
            "relevance-search route.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{BASE_URL}/paper/DOI:10.9999/zzzz-nonexistent"),
            client_call=_p5_client,
            notes="Syntactically valid unassigned DOI; documented answer is 404 "
            "with a JSON error body.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=SEARCH, params={"query": "malaria", "limit": "1"}),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="semanticscholar.bulk-token-repeat",
        api="semanticscholar",
        item_ids=["semanticscholar-05"],
        description=(
            "The /search/bulk continuation token can repeat: a consumer that follows "
            "tokens re-fetches the same 1000-record page."
        ),
        expected_upstream_defect=(
            "Two consecutive bulk pages carry the same continuation token, so a naive "
            "follower stores duplicate pages."
        ),
        raw=_bulk_token_raw,
        client=_bulk_token_client,
        repeats=1,
    ),
    TargetedProbe(
        probe_id="semanticscholar.citations-window-10000",
        api="semanticscholar",
        item_ids=["semanticscholar-06"],
        description=(
            "The citations and references routes serve at most the most recent "
            "10,000 edges per paper; older edges cannot be reached."
        ),
        expected_upstream_defect=(
            "The citation walk ends at exactly 10,000 edges while the paper carries "
            "more, with next simply absent and no error."
        ),
        raw=_citations_window_raw,
        client=None,
        repeats=1,
    ),
]

"""The Crossref conformance battery and targeted probes.

Crossref signals errors with HTTP statuses (400 for bad query parameters
and filters, 404 for missing records), so the convention is HTTP_STATUS
and ``native_error`` always reports None. The mailto credential puts the
run in the polite pool. List responses wrap in ``message`` with totals in
``total-results``, records in ``items``, the applied page size in
``items-per-page``, and a ``next-cursor`` for deep paging.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.crossref import CrossrefClient, FunderFilters, WorksFilters
from bibliofabric.crossref.config import CrossrefSettings
from bibliofabric.crossref.models import Work
from bibliofabric.paging import Page
from bibliofabric_monitor.classify import ClientOutcome
from bibliofabric_monitor.spec import (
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

BASE_URL = "https://api.crossref.org/v1"
WORKS = f"{BASE_URL}/works"

#: Crossref documents rows <= 1000.
DOCUMENTED_ROWS_MAX = 1000
#: offset + rows may not exceed 10,000.
OFFSET_WINDOW = 10_000

#: Two real, Crossref-registered DOIs for the doi:a|b OR-filter probe.
DOI_A = "10.1038/nature12373"
DOI_B = "10.1103/PhysRevLett.116.061102"


#: Ordinary-success status for descriptive checks.
HTTP_OK = 200


def _auth(credentials: Mapping[str, str]) -> AuthResult | None:
    """Send the mailto address as a query parameter when configured."""
    mailto = credentials.get("CROSSREF_MAILTO")
    if not mailto:
        return None
    return AuthResult(params={"mailto": mailto})


def _auth_params(credentials: Mapping[str, str]) -> dict[str, str]:
    auth = _auth(credentials)
    return dict(auth.params) if auth is not None else {}


def _client(credentials: Mapping[str, str]) -> CrossrefClient:
    """Build a CrossrefClient from the host credentials."""
    return CrossrefClient(
        CrossrefSettings(mailto=credentials.get("CROSSREF_MAILTO"), _env_file=None)
    )


def _message(response: RecordedResponse) -> dict:
    body = response.json()
    message = body.get("message") if isinstance(body, dict) else None
    return message if isinstance(message, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    value = _message(response).get("total-results")
    return value if isinstance(value, int) else None


def _ids(response: RecordedResponse) -> list[str]:
    items = _message(response).get("items", [])
    return [
        str(item.get("DOI"))
        for item in items
        if isinstance(item, dict) and item.get("DOI")
    ]


def _native_error(response: RecordedResponse) -> None:
    """Crossref reports errors by status, not in a 200 body."""
    return


def _echoed_page_size(response: RecordedResponse) -> int | None:
    value = _message(response).get("items-per-page")
    return value if isinstance(value, int) else None


def _has_next_link(response: RecordedResponse) -> bool:
    return _message(response).get("next-cursor") is not None


async def _page_observation(
    credentials: Mapping[str, str], note: str, page: Page[Work]
) -> ClientObservation:
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(work.doi) for work in page.results[:10] if work.doi],
        note=note,
    )


async def _search_page(
    context: ProbeContext, note: str, filters: WorksFilters, page: int, page_size: int
) -> ClientObservation:
    async with _client(context.credentials) as client:
        result = await client.works.search(filters, page=page, page_size=page_size)
    return await _page_observation(context.credentials, note, result)


async def _p1_client(context: ProbeContext) -> ClientObservation:
    return await _search_page(
        context,
        "works.search(WorksFilters(from_pub_date='notadate'), page_size=1)",
        WorksFilters(from_pub_date="notadate"),
        page=1,
        page_size=1,
    )


async def _p2_client(context: ProbeContext) -> ClientObservation:
    filters = WorksFilters(**{"frm-pub-date": "2024"})
    return await _search_page(
        context,
        "works.search({'frm-pub-date': '2024'}, page_size=1)",
        filters,
        page=1,
        page_size=1,
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        result = await client.works.search(page_size=10000)
    return await _page_observation(
        context.credentials, "works.search(page_size=10000)", result
    )


async def _p4_client(context: ProbeContext) -> ClientObservation:
    return await _search_page(
        context,
        "works.search(page=1001, page_size=20)",
        WorksFilters(),
        page=1001,
        page_size=20,
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        work = await client.works.get("10.9999/zzzz-nonexistent")
    return ClientObservation(
        count=1, ids=[str(work.doi)], note="works.get('10.9999/zzzz-nonexistent')"
    )


async def _doi_or_raw(context: ProbeContext) -> Observation:
    """Bare probe of filter=doi:a|b, the OR syntax Crossref answers with 0."""
    merged = Req(
        url=WORKS,
        params={
            **_auth_params(context.credentials),
            "filter": f"doi:{DOI_A}|{DOI_B}",
            "rows": "10",
        },
    )
    outcome = await context.client.send("crossref.doi-or-filter.raw", merged)
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    count = _count(outcome.response)
    if status != HTTP_OK:
        return Observation(reproduced=None, details={"status": status, "count": count})
    if count is None:
        return Observation(
            reproduced=None,
            details={"status": status, "problem": "unreadable_count"},
        )
    return Observation(
        reproduced=count == 0, details={"status": status, "count": count}
    )


async def _doi_or_client(context: ProbeContext) -> ClientObservation:
    """The same lookup through the client, which uses the repeated-key OR form."""
    filters = WorksFilters(doi=[DOI_A, DOI_B])
    async with _client(context.credentials) as client:
        page = await client.works.search(filters, page_size=10)
    return await _page_observation(
        context.credentials, "works.search(WorksFilters(doi=[a, b]))", page
    )


#: The funder and license queries the location and licenses probes compare.
FUNDER_QUERY = "Netherlands"
LICENSE_QUERY = "creative commons"


async def _funders_location_raw(context: ProbeContext) -> Observation:
    """The location filter on /funders: silent zero or a loud rejection."""
    outcome = await context.client.send(
        "crossref.funders-location-filter.raw",
        Req(
            url=f"{BASE_URL}/funders",
            params={
                **_auth_params(context.credentials),
                "query": FUNDER_QUERY,
                "location": FUNDER_QUERY,
                "rows": "1",
            },
        ),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    count = _count(outcome.response) if status == HTTP_OK else None
    if status != HTTP_OK or count is None:
        problem = f"http_{status}" if status != HTTP_OK else "unreadable_count"
        return Observation(
            reproduced=None,
            details={"status": status, "count": count, "problem": problem},
        )
    return Observation(
        reproduced=count == 0, details={"status": status, "count": count}
    )


async def _funders_location_client(context: ProbeContext) -> ClientObservation:
    filters = FunderFilters(location=FUNDER_QUERY)
    async with _client(context.credentials) as client:
        page = await client.funders.search(filters, query=FUNDER_QUERY, page_size=1)
    return ClientObservation(count=page.total, note="funders.search(location=...)")


async def _licenses_query_raw(context: ProbeContext) -> Observation:
    """Compare /licenses?query against the plain license list."""
    details: dict[str, Any] = {}
    counts: dict[str, int | None] = {}
    statuses: dict[str, int] = {}
    for label, params in (
        ("query", {"query": LICENSE_QUERY, "rows": "1"}),
        ("plain", {"rows": "1"}),
    ):
        outcome = await context.client.send(
            f"crossref.licenses-query-zero.raw.{label}",
            Req(
                url=f"{BASE_URL}/licenses",
                params={**_auth_params(context.credentials), **params},
            ),
        )
        if outcome.response is None:
            details["problem"] = outcome.problem or "transport_error"
            return Observation(reproduced=None, details=details)
        counts[label] = _count(outcome.response)
        statuses[label] = outcome.response.status_code
    details["statuses"] = statuses
    for label, status in statuses.items():
        if status != HTTP_OK:
            details["problem"] = f"http_{status}_{label}"
            return Observation(reproduced=None, details=details)
    if counts.get("query") is None or counts.get("plain") is None:
        details["problem"] = "unreadable_count"
        return Observation(reproduced=None, details=details)
    return Observation(
        reproduced=counts.get("query") == 0 and (counts.get("plain") or 0) > 0,
        details={**details, "total_results": counts},
    )


async def _licenses_query_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.licenses.search(query=LICENSE_QUERY, page_size=1)
    return ClientObservation(count=page.total, note="licenses.search(query=...)")


async def _cursor_unstable_raw(context: ProbeContext) -> Observation:
    """Walk one index-date window by cursor twice and diff the ordered DOIs."""
    details: dict[str, Any] = {}
    walks: list[list[str]] = []
    params_base = {
        **_auth_params(context.credentials),
        "filter": "from-index-date:2026-01-01,until-index-date:2026-01-02",
        "rows": "100",
    }
    for walk in (1, 2):
        dois: list[str] = []
        cursor = "*"
        for page in range(5):
            outcome = await context.client.send(
                f"crossref.cursor-unstable.raw.walk{walk}.page{page}",
                Req(url=WORKS, params={**params_base, "cursor": cursor}),
            )
            if outcome.response is None:
                details["problem"] = outcome.problem or "transport_error"
                return Observation(reproduced=None, details=details)
            if outcome.response.status_code != HTTP_OK:
                details["problem"] = (
                    f"http_{outcome.response.status_code}_walk{walk}_page{page}"
                )
                return Observation(reproduced=None, details=details)
            message = _message(outcome.response)
            dois.extend(str(item.get("DOI")) for item in message.get("items", []))
            cursor = message.get("next-cursor")
            if not cursor:
                break
        walks.append(dois)
    details["walk_lengths"] = [len(walk) for walk in walks]
    if not walks[0] or not walks[1]:
        details["problem"] = "empty_walk"
        return Observation(reproduced=None, details=details)
    return Observation(
        reproduced=bool(walks[0] != walks[1]),
        details={**details, "identical": walks[0] == walks[1]},
    )


BATTERY = ApiBattery(
    api="crossref",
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
                url=WORKS,
                params={"filter": "from-pub-date:notadate", "rows": "1"},
            ),
            baselines={"unfiltered": Req(url=WORKS, params={"rows": "1"})},
            client_call=_p1_client,
            notes="Invalid value for a typed filter (from-pub-date is a date).",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=WORKS,
                params={"filter": "frm-pub-date:2024", "rows": "1"},
            ),
            baselines={
                "unfiltered": Req(url=WORKS, params={"rows": "1"}),
                "filtered": Req(
                    url=WORKS, params={"filter": "from-pub-date:2024", "rows": "1"}
                ),
            },
            client_call=_p2_client,
            notes="Typo of a real filter name, sent in Crossref's filter= syntax.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=WORKS, params={"rows": "10000"}),
            requested_size=10000,
            documented_max=DOCUMENTED_ROWS_MAX,
            client_call=_p3_client,
            notes="Ten times the documented rows maximum, on the unfiltered works "
            "list whose total exceeds the request.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=WORKS, params={"offset": "20000", "rows": "20"}),
            baselines={
                "first_page": Req(url=WORKS, params={"offset": "0", "rows": "20"}),
                "last_in_window_page": Req(
                    url=WORKS, params={"offset": "9980", "rows": "20"}
                ),
            },
            requested_size=20,
            documented_max=20,
            window=OFFSET_WINDOW,
            client_call=_p4_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            notes="Offset 20,000, past the 10,000-result offset window; the client "
            "guards offset + rows > 10,000 with a ConfigurationError.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{WORKS}/10.9999/zzzz-nonexistent"),
            client_call=_p5_client,
            notes="Syntactically valid DOI that no registration agency has registered.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=WORKS, params={"rows": "1"}),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="crossref.doi-or-filter-zero",
        api="crossref",
        item_ids=["crossref-01"],
        description=(
            "filter=doi:a|b with two registered DOIs returns zero results, while the "
            "documented OR form (repeated keys, doi:a,doi:b) returns both."
        ),
        expected_upstream_defect=(
            "The pipe character inside one filter value finds no record, so the "
            "answer is total-results 0 with HTTP 200."
        ),
        raw=_doi_or_raw,
        client=_doi_or_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="crossref.funders-location-filter",
        api="crossref",
        item_ids=["crossref-02"],
        description=(
            "The location filter on /funders returns zero results for every value, "
            "including Netherlands, while plain queries match."
        ),
        expected_upstream_defect=(
            "/funders?query=Netherlands&location=Netherlands answers total-results 0 "
            "with HTTP 200; at T0 it answers 400 unknown-parameter, so the coded "
            "silent loss no longer reproduces."
        ),
        raw=_funders_location_raw,
        client=_funders_location_client,
        expected_client_outcome=ClientOutcome.CLIENT_RAISED,
    ),
    TargetedProbe(
        probe_id="crossref.licenses-query-zero",
        api="crossref",
        item_ids=["crossref-03"],
        description=(
            "The /licenses route ignores query and reports a total of 0 for every "
            "query, while the plain list serves about 30,000 entries."
        ),
        expected_upstream_defect=(
            "/licenses?query=creative commons answers total-results 0; at T0 the "
            "query answers 473, so the coded zero no longer reproduces."
        ),
        raw=_licenses_query_raw,
        client=_licenses_query_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
    TargetedProbe(
        probe_id="crossref.cursor-unstable-index-date",
        api="crossref",
        item_ids=["crossref-08"],
        description=(
            "Cursor result sets are no longer stable under index-date windows; "
            "incremental sync should prefer from/until-created-date windows."
        ),
        expected_upstream_defect=(
            "Two cursor walks over the same one-day index-date window return "
            "different ordered DOI lists."
        ),
        raw=_cursor_unstable_raw,
        client=None,
        repeats=1,
    ),
]

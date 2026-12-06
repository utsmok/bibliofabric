"""The DOAJ conformance battery and targeted probes.

DOAJ signals errors with HTTP statuses (400 for bad queries, 404 for a
missing record), so the convention is HTTP_STATUS and ``native_error``
always reports None. DOAJ metadata is CC0, so body excerpts are allowed.
Every page stays light (``pageSize=1`` unless the probe needs more), and
the runner's baseline cache reuses identical requests across cases.
"""

from collections.abc import Mapping
from urllib.parse import quote

from bibliofabric.doaj import DoajClient
from bibliofabric.doaj.config import DoajSettings
from bibliofabric_monitor.classify import ClientOutcome
from bibliofabric_monitor.spec import (
    ApiBattery,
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

#: HTTP status the battery treats as success.
HTTP_OK = 200

BASE_URL = "https://doaj.org/api/v4"
JOURNALS_STAR = f"{BASE_URL}/search/journals/*"


def _journals_url(query: str) -> str:
    return f"{BASE_URL}/search/journals/{quote(query, safe='')}"


def _articles_url(query: str) -> str:
    return f"{BASE_URL}/search/articles/{quote(query, safe='')}"


#: DOAJ documents 50 as the effective pageSize maximum.
DOCUMENTED_PAGE_SIZE_MAX = 50
#: One query serves at most 1000 records.
WINDOW = 1000

#: A syntactically valid DOI that no article carries (checked live 2026-12-06).
MISSING_DOI = "10.9999/no-such-article"


def _count(response: RecordedResponse) -> int | None:
    body = response.json()
    value = body.get("total") if isinstance(body, dict) else None
    return value if isinstance(value, int) else None


def _ids(response: RecordedResponse) -> list[str]:
    results = response.json().get("results", [])
    return [
        str(item.get("id"))
        for item in results
        if isinstance(item, dict) and item.get("id")
    ]


def _native_error(response: RecordedResponse) -> str | None:
    """DOAJ reports errors by status, not inside a 200 body."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    value = response.json().get("pageSize")
    return value if isinstance(value, int) else None


def _has_next_link(response: RecordedResponse) -> bool:
    body = response.json()
    return body.get("page", 1) < max(int(body.get("total") or 0), 1)


def _client(credentials: Mapping[str, str]) -> DoajClient:
    return DoajClient(DoajSettings(_env_file=None))


async def _p3_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.journals.search(query="*", page_size=500)
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(item.id) for item in page.results[:10] if item.id],
        note="journals.search('*', page_size=500); the dialect caps at 50",
    )


async def _p4_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.journals.search(query="*", page=21, page_size=50)
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(item.id) for item in page.results[:10] if item.id],
        note="journals.search('*', page=21, page_size=50)",
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        article = await client.articles.get(MISSING_DOI)
    return ClientObservation(
        count=1,
        ids=[str(article.id)] if article.id else [],
        note=f"articles.get({MISSING_DOI!r})",
    )


async def _license_spelling_raw(context: ProbeContext) -> Observation:
    """license:cc-by answers 0 where the stored spelling 'CC BY' matches."""
    low = await context.client.send(
        "doaj.license-spelling.raw-low",
        Req(url=_journals_url("license:cc-by"), params={"pageSize": "1"}),
    )
    ok = await context.client.send(
        "doaj.license-spelling.raw-ok",
        Req(url=_journals_url('license:"CC BY"'), params={"pageSize": "1"}),
    )
    low_response = low.response
    ok_response = ok.response
    if (
        low_response is None
        or ok_response is None
        or low_response.status_code != HTTP_OK
        or ok_response.status_code != HTTP_OK
    ):
        return Observation(reproduced=None, details={"problem": "transport_or_status"})
    low_total = _count(low_response)
    ok_total = _count(ok_response)
    return Observation(
        reproduced=(low_total == 0 and ok_total is not None and ok_total > 0),
        details={
            "count": low_total,
            "status_low": low_response.status_code,
            "total_low": low_total,
            "status_ok": ok_response.status_code,
            "total_ok": ok_total,
        },
    )


async def _license_spelling_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.journals.search(query="license:cc-by", page_size=1)
    return ClientObservation(
        count=page.total,
        ids=[str(item.id) for item in page.results[:5] if item.id],
        note="journals.search('license:cc-by')",
    )


async def _strange_query_raw(context: ProbeContext) -> Observation:
    """title:::x is unparseable syntax that answers 200 with results."""
    outcome = await context.client.send(
        "doaj.strange-query.raw",
        Req(url=_journals_url("title:::x"), params={"pageSize": "1"}),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    total = _count(outcome.response)
    return Observation(
        reproduced=(
            outcome.response.status_code == HTTP_OK and total is not None and total > 0
        ),
        details={
            "count": total,
            "status": outcome.response.status_code,
            "total": total,
        },
    )


async def _strange_query_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.journals.search(query="title:::x", page_size=1)
    return ClientObservation(
        count=page.total,
        ids=[str(item.id) for item in page.results[:5] if item.id],
        note="journals.search('title:::x')",
    )


BATTERY = ApiBattery(
    api="doaj",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    min_interval=1.0,
    license_allows_excerpt=True,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(url=JOURNALS_STAR, params={"pageSize": "notanumber"}),
            baselines={"unfiltered": Req(url=JOURNALS_STAR, params={"pageSize": "1"})},
            notes="Invalid value for the typed pageSize parameter; DOAJ answered "
            "400 'Page size was not an integer' when checked on 2026-12-06.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(url=JOURNALS_STAR, params={"pgeSize": "50"}),
            baselines={
                "unfiltered": Req(url=JOURNALS_STAR),
                "filtered": Req(url=JOURNALS_STAR, params={"pageSize": "50"}),
            },
            notes="Typo of the pageSize key; DOAJ has no other query parameter "
            "because the query lives in the path.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=JOURNALS_STAR, params={"pageSize": "500"}),
            requested_size=500,
            documented_max=DOCUMENTED_PAGE_SIZE_MAX,
            notes="Ten times the effective 50-record maximum on the match-all "
            "journal list whose total exceeds the request; the envelope echoes "
            "the applied size.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=JOURNALS_STAR, params={"page": "21", "pageSize": "50"}),
            baselines={
                "first_page": Req(
                    url=JOURNALS_STAR, params={"page": "1", "pageSize": "50"}
                ),
                "last_in_window_page": Req(
                    url=JOURNALS_STAR, params={"page": "20", "pageSize": "50"}
                ),
            },
            window=WINDOW,
            client_call=_p4_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            notes="One page past the 1000-record window; DOAJ answers 400 and "
            "the client checks the window against DOAJ_MAX_RECORDS before "
            "sending.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=_articles_url(f"doi:{MISSING_DOI}")),
            client_call=_p5_client,
            notes="Syntactically valid nonexistent DOI on the identifier lookup "
            "route; DOAJ has no direct by-DOI route, so the lookup is the "
            "fielded search that get() uses. Live check answered 200 total 0.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=JOURNALS_STAR, params={"pageSize": "1"}),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="doaj.license-spelling",
        api="doaj",
        item_ids=["doaj-04"],
        description=(
            "The license filter needs the stored spelling: license:cc-by answers "
            'total 0 with HTTP 200 where license:"CC BY" matches thousands.'
        ),
        expected_upstream_defect=(
            "A valid-syntax query with a wrongly spelled value silently returns "
            "the wrong zero instead of an error."
        ),
        raw=_license_spelling_raw,
        client=_license_spelling_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
    TargetedProbe(
        probe_id="doaj.strange-query",
        api="doaj",
        item_ids=["doaj-06"],
        description=(
            "title:::x is unparseable query syntax that answers 200 with 27 "
            "results instead of a 400."
        ),
        expected_upstream_defect=(
            "An unparseable query is silently interpreted, so the consumer "
            "stores a result set for a query that should have failed."
        ),
        raw=_strange_query_raw,
        client=_strange_query_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
]

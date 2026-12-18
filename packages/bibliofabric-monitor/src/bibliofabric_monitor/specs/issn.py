"""The ISSN Portal conformance battery and targeted probes.

The portal's machine routes answer JSON-LD under ``/resource``; ``/search``
and ``/ltwa`` serve server-rendered HTML whatever the request asks for.
Errors arrive with HTTP statuses, so the convention is HTTP_STATUS and
``native_error`` always reports None. The metadata is not CC0, so body
excerpts stay off. The battery reads the LTWA table, whose rows are the
one list the portal serves predictably.
"""

from collections.abc import Mapping

from bibliofabric.issn import IssnClient
from bibliofabric.issn.config import IssnSettings
from bibliofabric.issn.ltwa_parser import parse_ltwa_page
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

BASE_URL = "https://portal.issn.org"
LTWA = f"{BASE_URL}/ltwa"

#: Page sizes the LTWA form serves; any other value answers an error page.
LTWA_PAGE_SIZES = (20, 30, 50, 100)
DOCUMENTED_PAGE_SIZE_MAX = 100

#: A valid-check-digit ISSN that is not registered (checked live 2026-12-06).
MISSING_ISSN = "9999-9994"

#: The record routes answer JSON-LD only under this Accept header.
_JSON_LD = {"Accept": "application/ld+json"}


def _count(response: RecordedResponse) -> int | None:
    """Count the rows of an LTWA page; the table reports no total."""
    return len(parse_ltwa_page(response.text()))


def _ids(response: RecordedResponse) -> list[str]:
    return [entry.word for entry in parse_ltwa_page(response.text())]


def _native_error(response: RecordedResponse) -> str | None:
    """Errors arrive with HTTP statuses; the HTML pages carry no machine field."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> IssnClient:
    return IssnClient(IssnSettings(_env_file=None))


def _ltwa_req(page: str, page_size: str) -> Req:
    return Req(
        url=LTWA,
        params={"page": page, "page_size": page_size, "order": "asc", "sort": "word"},
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        record = await client.records.get(MISSING_ISSN)
    return ClientObservation(
        count=1,
        ids=[record.title] if record.title else [],
        note=f"records.get({MISSING_ISSN!r})",
    )


async def _bad_page_size_raw(context: ProbeContext) -> Observation:
    """page_size=19 answers 200 with an error alert and no table."""
    outcome = await context.client.send("issn.bad-page-size.raw", _ltwa_req("1", "19"))
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    response = outcome.response
    rows = _count(response) if response.status_code == HTTP_OK else None
    return Observation(
        reproduced=(
            response.status_code == HTTP_OK
            and rows == 0
            and "ltwa-results__table-row" not in response.text()
        ),
        details={"status": response.status_code, "rows": rows},
    )


async def _bad_page_size_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.ltwa.search(page_size=19)
    return ClientObservation(
        count=len(page.results),
        note="ltwa.search(page_size=19)",
    )


BATTERY = ApiBattery(
    api="issn",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    min_interval=1.0,
    license_allows_excerpt=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=_ltwa_req("1", "19"),
            baselines={"unfiltered": _ltwa_req("1", "20")},
            notes="Invalid value for the page_size parameter: 19 is not one of "
            "the sizes the form serves (20/30/50/100). Live check answered a "
            "200 page with an error alert and no rows.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=LTWA,
                params={
                    "page": "1",
                    "page_siez": "100",
                    "order": "asc",
                    "sort": "word",
                },
            ),
            baselines={
                "unfiltered": _ltwa_req("1", "20"),
                "filtered": _ltwa_req("1", "100"),
            },
            notes="Typo of the page_size key on the LTWA table.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=_ltwa_req("1", "1000"),
            requested_size=1000,
            documented_max=DOCUMENTED_PAGE_SIZE_MAX,
            notes="Ten times the largest served page size on the LTWA table, "
            "whose full row count exceeds the request.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=LTWA, params={}),
            na_reason="No documented paging window exists: the LTWA table "
            "reports no total (walking is the only depth measure) and the "
            "/search totals vary by query, so no window can be probed.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=f"{BASE_URL}/resource/ISSN/{MISSING_ISSN}", headers=dict(_JSON_LD)
            ),
            client_call=_p5_client,
            notes="Valid-check-digit ISSN that is not registered, on the "
            "JSON-LD record route; live check answered 404 with a JSON error "
            "body, so the miss is loud.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=_ltwa_req("1", "20"),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="issn.bad-page-size",
        api="issn",
        item_ids=["issn-10"],
        description=(
            "A page_size outside 20/30/50/100 answers a 200 page with an error "
            "alert and no result table, so a status-only scraper records an "
            "empty result as the answer."
        ),
        expected_upstream_defect=(
            "Invalid input is answered with 200 and an error body instead of "
            "an HTTP status error."
        ),
        raw=_bad_page_size_raw,
        client=_bad_page_size_client,
        expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
    ),
]

"""The NSSD (National Social Sciences Database) conformance battery.

NSSD serves search via a single form-encoded POST route at
``https://www.ncpssd.cn/searchHandler/search`` without credentials. The
endpoint requires field-coded search expressions and has no per-record route
or typed filter parameters. Reuse requires attribution, so body excerpts stay
off.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.nssd import NssdClient, NssdSettings
from bibliofabric.nssd.dialect import (
    NSSD_API_BASE_URL,
    NSSD_MAX_PAGE_SIZE,
    NSSD_SEARCH_PATH,
)
from bibliofabric_monitor.spec import (
    ApiBattery,
    BatteryCase,
    ClientObservation,
    ErrorConvention,
    Probe,
    ProbeContext,
    Req,
    TargetedProbe,
)
from bibliofabric_monitor.transport import RecordedResponse

SEARCH_URL = f"{NSSD_API_BASE_URL}/{NSSD_SEARCH_PATH}"

#: Field-coded search expression with a large result set.
EXAMPLE_EXPRESSION = '(IKTE="乡村治理" OR IKST="乡村治理")'


def _body(response: RecordedResponse) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _data(response: RecordedResponse) -> dict[str, Any]:
    data = _body(response).get("data")
    return data if isinstance(data, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    total = _data(response).get("total")
    return total if isinstance(total, int) else None


def _ids(response: RecordedResponse) -> list[str]:
    rows = _data(response).get("rows")
    if not isinstance(rows, list):
        return []
    return [
        str(row.get("id") or row.get("lngid"))
        for row in rows
        if isinstance(row, dict) and (row.get("id") or row.get("lngid")) is not None
    ]


def _native_error(response: RecordedResponse) -> str | None:
    body = _body(response)
    code = body.get("code")
    if isinstance(code, int) and code not in (0, 200):
        return str(body.get("msg") or body.get("message") or f"code={code}")
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> NssdClient:
    return NssdClient(
        NssdSettings(_env_file=None),
        mailto=credentials.get("MONITOR_MAILTO"),
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.works.search(query=EXAMPLE_EXPRESSION, page_size=2000)
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(item.id) for item in page.results[:10] if item.id is not None],
        note="works.search(query=..., page_size=2000)",
    )


BATTERY = ApiBattery(
    api="nssd",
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
            request=Req(
                url=SEARCH_URL,
                method="POST",
                data={"search": EXAMPLE_EXPRESSION, "pageNum": "1", "pageSize": "1"},
            ),
            na_reason="NSSD's searchHandler/search route exposes no typed filter "
            "parameters; queries travel as field-coded expressions.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=SEARCH_URL,
                method="POST",
                data={
                    "search": EXAMPLE_EXPRESSION,
                    "pageNum": "1",
                    "pageSize": "1",
                    "bogusFilter": "2024",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=SEARCH_URL,
                    method="POST",
                    data={
                        "search": EXAMPLE_EXPRESSION,
                        "pageNum": "1",
                        "pageSize": "1",
                    },
                )
            },
            notes="Unknown form field bogusFilter sent alongside a valid search.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=SEARCH_URL,
                method="POST",
                data={
                    "search": EXAMPLE_EXPRESSION,
                    "pageNum": "1",
                    "pageSize": "2000",
                },
            ),
            requested_size=2000,
            documented_max=NSSD_MAX_PAGE_SIZE,
            client_call=_p3_client,
            notes="10x the verified 200-row pageSize bound.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=SEARCH_URL,
                method="POST",
                data={"search": EXAMPLE_EXPRESSION, "pageNum": "1", "pageSize": "1"},
            ),
            na_reason="NSSD documents no paging window cap and forbids bulk downloading.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=SEARCH_URL,
                method="POST",
                data={"search": EXAMPLE_EXPRESSION, "pageNum": "1", "pageSize": "1"},
            ),
            na_reason="NSSD exposes no per-record lookup route.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=SEARCH_URL,
                method="POST",
                data={"search": EXAMPLE_EXPRESSION, "pageNum": "1", "pageSize": "1"},
            ),
            notes="Descriptive: quota headers on an ordinary 200 search POST.",
        ),
    ],
)

TARGETED: list[TargetedProbe] = []

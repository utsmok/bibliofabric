"""The Open Textbook Library conformance battery and targeted probes.

The University of Minnesota Open Textbook Library API at
``https://open.umn.edu/opentextbooks`` requires no credentials. Pages hold a
fixed 10 textbooks (no page-size parameter), and filter keys like
``licenses[]`` require the trailing brackets (bare ``licenses=`` is silently
ignored). Metadata is not declared CC0, so body excerpts stay off.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.opentextbooklibrary import (
    OpenTextbookLibraryClient,
    OpenTextbookLibrarySettings,
    TextbookFilters,
)
from bibliofabric.opentextbooklibrary.dialect import OTL_API_BASE_URL
from bibliofabric_monitor.classify import EQUAL_COUNT_TOLERANCE, ClientOutcome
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
    status_unobserved,
)
from bibliofabric_monitor.transport import RecordedResponse

TEXTBOOKS_URL = f"{OTL_API_BASE_URL}/textbooks.json"
TEXTBOOK_ITEM_URL = f"{OTL_API_BASE_URL}/textbooks"

#: Syntactically valid textbook id that does not exist.
MISSING_TEXTBOOK_ID = 999999999

HTTP_OK = 200


def _body(response: RecordedResponse) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    body = _body(response)
    links = body.get("links")
    if isinstance(links, dict) and isinstance(links.get("total_count"), int):
        return links["total_count"]
    data = body.get("data")
    if isinstance(data, list):
        return len(data)
    if isinstance(data, dict) and data.get("id") is not None:
        return 1
    return None


def _ids(response: RecordedResponse) -> list[str]:
    data = _body(response).get("data")
    if isinstance(data, list):
        return [
            str(item["id"])
            for item in data
            if isinstance(item, dict) and item.get("id") is not None
        ]
    if isinstance(data, dict) and data.get("id") is not None:
        return [str(data["id"])]
    return []


def _native_error(response: RecordedResponse) -> str | None:
    """Open Textbook Library signals errors by HTTP status."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    links = _body(response).get("links")
    return isinstance(links, dict) and links.get("next") is not None


def _client(credentials: Mapping[str, str]) -> OpenTextbookLibraryClient:
    return OpenTextbookLibraryClient(
        OpenTextbookLibrarySettings(_env_file=None),
        mailto=credentials.get("MONITOR_MAILTO"),
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        textbook = await client.textbooks.get(MISSING_TEXTBOOK_ID)
    return ClientObservation(
        count=1,
        ids=[str(textbook.id)] if textbook.id is not None else [],
        note=f"textbooks.get({MISSING_TEXTBOOK_ID})",
    )


async def _bare_licenses_ignored_raw(context: ProbeContext) -> Observation:
    """Verify bare licenses=Attribution is silently ignored without []."""
    plain = await context.client.send(
        "opentextbooklibrary.bare-licenses-ignored.raw.plain",
        Req(url=TEXTBOOKS_URL, params={"page": "1"}),
    )
    bracketed = await context.client.send(
        "opentextbooklibrary.bare-licenses-ignored.raw.bracketed",
        Req(url=TEXTBOOKS_URL, params={"licenses[]": "Attribution", "page": "1"}),
    )
    bare = await context.client.send(
        "opentextbooklibrary.bare-licenses-ignored.raw.bare",
        Req(url=TEXTBOOKS_URL, params={"licenses": "Attribution", "page": "1"}),
    )
    if plain.response is None or bracketed.response is None or bare.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    statuses = (
        plain.response.status_code,
        bracketed.response.status_code,
        bare.response.status_code,
    )
    if any(status_unobserved(s) or s != HTTP_OK for s in statuses):
        return Observation(reproduced=None, details={"statuses": list(statuses)})
    plain_total = _count(plain.response)
    bracketed_total = _count(bracketed.response)
    bare_total = _count(bare.response)
    reproduced = bool(
        plain_total
        and bracketed_total is not None
        and bare_total is not None
        and bracketed_total < plain_total
        and abs(bare_total - plain_total) / plain_total <= EQUAL_COUNT_TOLERANCE
    )
    return Observation(
        reproduced=reproduced,
        details={
            "plain_total": plain_total,
            "bracketed_total": bracketed_total,
            "bare_total": bare_total,
        },
    )


async def _bare_licenses_ignored_client(context: ProbeContext) -> ClientObservation:
    """The client always sends licenses[]= even for a single value."""
    async with _client(context.credentials) as client:
        page = await client.textbooks.search(
            TextbookFilters(licenses="Attribution"), page=1
        )
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        returned_silent=False,
        ids=[str(item.id) for item in page.results[:10] if item.id is not None],
        note="textbooks.search(TextbookFilters(licenses='Attribution'), page=1)",
    )


BATTERY = ApiBattery(
    api="opentextbooklibrary",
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
                url=TEXTBOOKS_URL,
                params={"licenses[]": "NotALicense", "page": "1"},
            ),
            baselines={"unfiltered": Req(url=TEXTBOOKS_URL, params={"page": "1"})},
            notes="Invalid license enum value in licenses[].",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=TEXTBOOKS_URL,
                params={"licens[]": "Attribution", "page": "1"},
            ),
            baselines={
                "unfiltered": Req(url=TEXTBOOKS_URL, params={"page": "1"}),
                "filtered": Req(
                    url=TEXTBOOKS_URL,
                    params={"licenses[]": "Attribution", "page": "1"},
                ),
            },
            notes="Misspelled filter key licens[] instead of licenses[].",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=TEXTBOOKS_URL, params={"page": "1"}),
            na_reason="Open Textbook Library returns a fixed 10 records per page "
            "and accepts no page-size parameter.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=TEXTBOOKS_URL, params={"page": "5000"}),
            na_reason="Open Textbook Library has no deep offset window; the full "
            "catalog is ~2,000 records and pages past the end return empty data.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{TEXTBOOK_ITEM_URL}/{MISSING_TEXTBOOK_ID}.json"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Nonexistent textbook id; upstream answers 404 and client raises NotFoundError.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=TEXTBOOKS_URL, params={"page": "1"}),
            notes="Descriptive: quota headers on an ordinary 200 textbooks listing.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="opentextbooklibrary.bare-licenses-ignored",
        api="opentextbooklibrary",
        description="Bare licenses=Attribution without [] brackets is silently "
        "ignored and returns the unfiltered catalog.",
        expected_upstream_defect=(
            "The total for bare licenses=Attribution equals the unfiltered total "
            "instead of the filtered total."
        ),
        raw=_bare_licenses_ignored_raw,
        client=_bare_licenses_ignored_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
]

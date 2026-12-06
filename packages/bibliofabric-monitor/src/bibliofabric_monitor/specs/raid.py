"""The RAiD conformance battery and targeted probes.

The RAiD Federation API reports errors by HTTP status with a
``{"error", "message"}`` JSON body (400 for an unknown parameter or an
unparseable timestamp, 404 for a missing RAiD), so the convention is
HTTP_STATUS and ``native_error`` always reports None. Search answers
live at ``/raid`` and carry ``raids``, ``totalCount``, ``pageInfo``
(``limit``, ``hasNextPage``, ``endCursor``), and a ``sources`` block;
paging is one opaque cursor with ``limit`` capped at 100. The API
enforces no rate limit and publishes no quota headers; it publishes no
CC0 statement either, so the run keeps no body excerpts.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.raid import RaidClient, RaidFilters
from bibliofabric.raid.config import RaidSettings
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

BASE_URL = "https://api.raid.org"
SEARCH = f"{BASE_URL}/raid"
SERVICE_POINTS = f"{BASE_URL}/service-point"

#: A RAiD handle under an unregistered prefix, verified live against
#: api.raid.org (404).
MISSING_RAID = "10.9999/monitor-nonexistent"
#: A live RAiD handle from the RAiD documentation, for the filter baseline.
LIVE_RAID = "10.26259/488751"

#: limit accepts 1 to 100 and larger values are capped.
DOCUMENTED_PAGE_SIZE_MAX = 100
#: Service point ids of agencies predating block allocation start here.
LEGACY_SERVICE_POINT_ID = 20_000_000
#: The open-access type id every record carries once its embargo ended.
OPEN_ACCESS_TYPE_SUFFIX = "c_abf2"

HTTP_OK = 200


def _client(credentials: Mapping[str, str]) -> RaidClient:
    """Build a RaidClient; the API needs no credentials."""
    del credentials
    return RaidClient(RaidSettings(_env_file=None))


def _body(response: RecordedResponse) -> dict[str, Any]:
    body = response.json()
    return body if isinstance(body, dict) else {}


def _raids(response: RecordedResponse) -> list[Any]:
    value = _body(response).get("raids")
    return value if isinstance(value, list) else []


def _page_info(response: RecordedResponse) -> dict[str, Any]:
    value = _body(response).get("pageInfo")
    return value if isinstance(value, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    """Return ``totalCount``; a service-point array reports none."""
    value = _body(response).get("totalCount")
    if isinstance(value, int):
        return value
    records = _raids(response)
    return len(records) if records else None


def _ids(response: RecordedResponse) -> list[str]:
    ids = []
    for record in _raids(response):
        identifier = record.get("identifier", {}) if isinstance(record, dict) else {}
        if isinstance(identifier, dict) and identifier.get("id"):
            ids.append(str(identifier["id"]))
    return ids


def _native_error(response: RecordedResponse) -> None:
    """Error bodies arrive with 4xx statuses, not inside a 200 body."""
    return


def _echoed_page_size(response: RecordedResponse) -> int | None:
    value = _page_info(response).get("limit")
    return value if isinstance(value, int) else None


def _has_next_link(response: RecordedResponse) -> bool:
    return bool(_page_info(response).get("hasNextPage"))


async def _page_observation(
    note: str, page: Any, *, returned_silent: bool | None = None
) -> ClientObservation:
    return ClientObservation(
        count=page.total,
        returned_count=len(getattr(page, "results", [])),
        returned_silent=returned_silent,
        ids=_ids_of_page(page),
        note=note,
    )


def _ids_of_page(page: Any) -> list[str]:
    results = getattr(page, "results", [])
    ids = []
    for record in results[:10]:
        identifier = getattr(record, "identifier", None)
        value = getattr(identifier, "id", None)
        if value:
            ids.append(str(value))
    return ids


async def _p2_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.raids.search(
            filters=RaidFilters(raid=LIVE_RAID), page_size=1
        )
    return await _page_observation(
        f"raids.search(RaidFilters(raid={LIVE_RAID!r}))", page
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.raids.search(page_size=1000)
    return await _page_observation(
        "raids.search(page_size=1000); the client clamps limit to 100", page
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        record = await client.raids.get(MISSING_RAID)
    return ClientObservation(
        count=1, ids=_ids_of_page(record), note=f"raids.get({MISSING_RAID!r})"
    )


BATTERY = ApiBattery(
    api="raid",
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
            request=Req(url=SEARCH, params={"updatedSince": "bogus", "limit": "1"}),
            baselines={"unfiltered": Req(url=SEARCH, params={"limit": "1"})},
            notes="Invalid value for a typed filter (updatedSince takes epoch "
            "seconds or ISO 8601); the live route answers 400 naming the "
            "accepted forms.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(url=SEARCH, params={"rai": LIVE_RAID, "limit": "1"}),
            baselines={
                "unfiltered": Req(url=SEARCH, params={"limit": "1"}),
                "filtered": Req(url=SEARCH, params={"raid": LIVE_RAID, "limit": "1"}),
            },
            client_call=_p2_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
            notes="Typo of a real identifier filter key (rai instead of raid); "
            "the live route answers 400 naming the supported parameters.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=SEARCH, params={"limit": "1000"}),
            requested_size=1000,
            documented_max=DOCUMENTED_PAGE_SIZE_MAX,
            client_call=_p3_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
            notes="Ten times the documented limit maximum of 100, on the "
            "unfiltered collection whose total exceeds the request; "
            "pageInfo.limit reports the size applied.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=SEARCH, params={"limit": "100"}),
            na_reason="paging is one opaque cursor; there is no numeric paging window",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{SEARCH}/{MISSING_RAID}"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="A RAiD handle under an unregistered prefix; the live route "
            "answers 404 with the JSON error shape.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=SEARCH, params={"limit": "1"}),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)


async def _send(context: ProbeContext, ref: str, req: Req) -> RecordedResponse:
    outcome = await context.client.send(ref, req)
    if outcome.response is None:
        raise RuntimeError("transport_error")
    return outcome.response


def _record_updated(record: dict[str, Any]) -> str:
    metadata = record.get("metadata", {})
    return str(metadata.get("updated", "")) if isinstance(metadata, dict) else ""


async def _stale_embargo_raw(context: ProbeContext) -> Observation:
    """Bare probe of records carrying an expired embargo as still present."""
    cursor: str | None = None
    stale = 0
    scanned = 0
    for page in range(3):
        params = {"limit": "100"}
        if cursor:
            params["cursor"] = cursor
        response = await _send(
            context, f"raid.stale-embargo.raw.p{page}", Req(url=SEARCH, params=params)
        )
        if response.status_code != HTTP_OK:
            return Observation(
                reproduced=None,
                details={"status": response.status_code, "page": page},
            )
        for record in _raids(response):
            access = record.get("access", {}) if isinstance(record, dict) else {}
            if not isinstance(access, dict):
                continue
            scanned += 1
            type_id = str((access.get("type") or {}).get("id", ""))
            if access.get("embargoExpiry") and type_id.endswith(
                OPEN_ACCESS_TYPE_SUFFIX
            ):
                stale += 1
        info = _page_info(response)
        if stale or not info.get("hasNextPage"):
            break
        cursor = info.get("endCursor")
        if not isinstance(cursor, str) or not cursor:
            break
    reproduced = None
    if scanned:
        reproduced = stale > 0
    return Observation(
        reproduced=reproduced,
        details={"scanned": scanned, "stale_embargo": stale},
    )


async def _malformed_identifier_raw(context: ProbeContext) -> Observation:
    """Bare probe of a malformed identifier filter answering an empty result."""
    response = await _send(
        context,
        "raid.malformed-identifier.raw",
        Req(url=SEARCH, params={"raid": "10.9999%2Fbogus"}),
    )
    reproduced = None
    if response.status_code == HTTP_OK:
        reproduced = len(_raids(response)) == 0
    return Observation(
        reproduced=reproduced,
        details={
            "status": response.status_code,
            "matches": len(_raids(response)),
            "count": len(_raids(response)),
        },
    )


async def _malformed_identifier_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.raids.search(filters=RaidFilters(raid="10.9999/bogus"))
    return await _page_observation(
        "raids.search(RaidFilters(raid='10.9999/bogus'))",
        page,
        returned_silent=len(getattr(page, "results", [])) == 0,
    )


async def _regeneration_repeat_raw(context: ProbeContext) -> Observation:
    """Bare probe of a two-page crawl carrying a record twice with newer metadata."""
    seen: dict[str, str] = {}
    duplicates: list[str] = []
    cursor: str | None = None
    for page in range(2):
        params = {"limit": "100"}
        if cursor:
            params["cursor"] = cursor
        response = await _send(
            context,
            f"raid.regeneration-repeat.raw.p{page}",
            Req(url=SEARCH, params=params),
        )
        if response.status_code != HTTP_OK:
            return Observation(
                reproduced=None,
                details={"status": response.status_code, "page": page},
            )
        try:
            body = response.json()
        except ValueError:
            body = None
        if not isinstance(body, dict):
            return Observation(
                reproduced=None,
                details={"problem": "unreadable_body", "page": page},
            )
        for identifier, updated in (
            (record_id, _record_updated(record))
            for record_id, record in zip(_ids(response), _raids(response), strict=False)
        ):
            previous = seen.get(identifier)
            if previous is not None and previous != updated:
                duplicates.append(identifier)
            seen.setdefault(identifier, updated)
        cursor = _page_info(response).get("endCursor")
        if not isinstance(cursor, str) or not cursor:
            break
    if not seen and not duplicates:
        return Observation(reproduced=None, details={"problem": "empty_crawl"})
    return Observation(
        reproduced=bool(duplicates),
        details={
            "records_scanned": len(seen) + len(duplicates),
            "distinct_ids": len(seen),
            "duplicate_ids": duplicates[:5],
        },
    )


async def _shared_service_point_raw(context: ProbeContext) -> Observation:
    """Bare probe of legacy service point ids claimed by more than one agency."""
    response = await _send(
        context, "raid.shared-service-point.raw", Req(url=SERVICE_POINTS)
    )
    if response.status_code != HTTP_OK:
        return Observation(reproduced=None, details={"status": response.status_code})
    try:
        entries = response.json()
    except ValueError:
        return Observation(reproduced=None, details={"problem": "invalid_json"})
    if not isinstance(entries, list):
        return Observation(reproduced=None, details={"problem": "not_an_array"})
    owners: dict[int, set[str]] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        identifier = entry.get("id")
        owner = entry.get("identifierOwner")
        if isinstance(identifier, int):
            owners.setdefault(identifier, set()).add(str(owner))
    legacy_shared = [
        identifier
        for identifier, names in owners.items()
        if identifier >= LEGACY_SERVICE_POINT_ID and len(names) > 1
    ]
    legacy_ids = sum(
        1 for identifier in owners if identifier >= LEGACY_SERVICE_POINT_ID
    )
    return Observation(
        reproduced=bool(legacy_shared),
        details={
            "service_points": len(entries),
            "legacy_ids": legacy_ids,
            "shared_ids": legacy_shared[:5],
        },
    )


TARGETED = [
    TargetedProbe(
        probe_id="raid.stale-embargo",
        api="raid",
        item_ids=["raid-02"],
        description=(
            "access.embargoExpiry stays visible on records whose embargo has "
            "ended; live records carried it while every record answered the "
            "open-access type c_abf2."
        ),
        expected_upstream_defect=(
            "A record with an open-access type id ending c_abf2 still "
            "carries a non-null embargoExpiry."
        ),
        raw=_stale_embargo_raw,
    ),
    TargetedProbe(
        probe_id="raid.malformed-identifier-empty",
        api="raid",
        item_ids=["raid-05"],
        description=(
            "A malformed identifier filter answers an empty result rather "
            "than an error."
        ),
        expected_upstream_defect=(
            "raid=10.9999/bogus answers an empty raids list with HTTP 200."
        ),
        raw=_malformed_identifier_raw,
        client=_malformed_identifier_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
    TargetedProbe(
        probe_id="raid.regeneration-repeat",
        api="raid",
        item_ids=["raid-11"],
        description=(
            "If the dataset regenerates during a crawl, a record updated "
            "mid-crawl can arrive twice with its newer metadata."
        ),
        expected_upstream_defect=(
            "Two consecutive pages carry the same identifier.id with "
            "different metadata.updated values."
        ),
        raw=_regeneration_repeat_raw,
        repeats=3,
    ),
    TargetedProbe(
        probe_id="raid.shared-service-point-id",
        api="raid",
        item_ids=["raid-13"],
        description=(
            "Service point ids of agencies predating block allocation start "
            "at 20000000 and can share an id with another agency."
        ),
        expected_upstream_defect=(
            "The /service-point/ directory claims the same legacy id under "
            "more than one identifierOwner."
        ),
        raw=_shared_service_point_raw,
    ),
]

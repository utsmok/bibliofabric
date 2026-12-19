"""The lobid-gnd conformance battery and targeted probes.

lobid-gnd signals errors by HTTP status for search routes, but the
record route answers HTTP 500 (with a Spring template error body) for a
missing id, so the P5 battery case classifies as inconclusive by
design; the targeted probes do not cover a 500-behaviour item. The
count extractor reads the members on the page, so the Elasticsearch
page-size behavior shows up directly.
"""

from collections.abc import Mapping

from bibliofabric.lobidgnd import GndFilter, LobidGndClient, LobidGndSettings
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

SEARCH_URL = "https://lobid.org/gnd/search"
RECORD_URL = "https://lobid.org/gnd"

#: Bounds of a 2xx status; outside them the probe's answer is unreadable.
_SUCCESS_MIN = 200
_SUCCESS_MAX = 299

#: The API documentation lists size 1000 as the maximum.
DOCUMENTED_SIZE_MAX = 1000

#: The offset window the client dialect records; the client rejects
#: offsets past 9999 while the live API answers from=10000 normally
#: (verified live 2026-12-06).
SEARCH_WINDOW = 10000

#: A syntactically valid GND number that does not exist; confirmed live
#: 2026-12-06: the record route answers HTTP 500 with a Spring template
#: error body (lobidgnd-07).
MISSING_ID = "1185402380"


def _json(response: RecordedResponse) -> object:
    try:
        return response.json()
    except ValueError:
        return None


def _members(response: RecordedResponse) -> list[dict]:
    body = _json(response)
    if isinstance(body, dict) and isinstance(body.get("member"), list):
        return [member for member in body["member"] if isinstance(member, dict)]
    return []


def _count(response: RecordedResponse) -> int | None:
    return len(_members(response))


def _ids(response: RecordedResponse) -> list[str]:
    ids: list[str] = []
    for member in _members(response):
        id_value = member.get("id") or member.get("@id")
        ids.append(str(id_value) if id_value is not None else "unknown")
    return ids


def _native_error(response: RecordedResponse) -> str | None:
    body = _json(response)
    if isinstance(body, dict) and body.get("error") is not None:
        return str(body["error"])
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> LobidGndClient:
    """Build a LobidGndClient from the host credentials (none are needed)."""
    return LobidGndClient(
        LobidGndSettings(_env_file=None), mailto=credentials.get("MONITOR_MAILTO")
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    """The client passes GndFilter values through unvalidated upstream."""
    async with _client(context.credentials) as client:
        page = await client.authorities.search(
            query="preferredName:Twain",
            filters=GndFilter(entity_type="BogusType"),
            page_size=5,
        )
    return ClientObservation(
        count=len(page), note="authorities.search(filter=type:BogusType)"
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    """The client clamps the page size to 1000 before sending."""
    async with _client(context.credentials) as client:
        page = await client.authorities.search(query="*", page_size=10000)
    return ClientObservation(count=len(page), note="authorities.search(size=10000)")


async def _p4_client(context: ProbeContext) -> ClientObservation:
    """The client rejects the offset past the dialect maximum."""
    async with _client(context.credentials) as client:
        page = await client.authorities.search(query="*", page=2001, page_size=5)
    return ClientObservation(count=len(page), note="authorities.search(offset=10000)")


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        record = await client.authorities.get(MISSING_ID)
    return ClientObservation(
        count=1, ids=[str(record.id)], note=f"authorities.get({MISSING_ID})"
    )


async def _deep_offset_raw(context: ProbeContext) -> Observation:
    first = await context.client.send(
        "lobidgnd.deep-offset-wrap.first",
        Req(url=SEARCH_URL, params={"q": "type:Country", "from": "0", "size": "3"}),
    )
    deep = await context.client.send(
        "lobidgnd.deep-offset-wrap.deep",
        Req(url=SEARCH_URL, params={"q": "type:Country", "from": "10000", "size": "3"}),
    )
    first_response, deep_response = first.response, deep.response
    if first_response is None or deep_response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})

    def _read(response: RecordedResponse) -> tuple[int | None, list[str]]:
        body = _json(response)
        total = body.get("totalItems") if isinstance(body, dict) else None
        return (total if isinstance(total, int) else None, _ids(response))

    first_total, first_ids = _read(first_response)
    deep_total, deep_ids = _read(deep_response)
    details = {
        "first_status": first_response.status_code,
        "first_total": first_total,
        "first_ids": first_ids,
        "deep_status": deep_response.status_code,
        "deep_total": deep_total,
        "deep_ids": deep_ids,
        "count": deep_total,
    }
    for label, response in (("first", first_response), ("deep", deep_response)):
        if not _SUCCESS_MIN <= response.status_code <= _SUCCESS_MAX:
            details["problem"] = f"{label}_status_{response.status_code}"
            return Observation(reproduced=None, details=details)
    if first_total is None or not first_ids:
        details["problem"] = "first_page_unreadable"
        return Observation(reproduced=None, details=details)
    if first_total <= SEARCH_WINDOW:
        details["problem"] = "deep_offset_past_end"
        return Observation(reproduced=None, details=details)
    return Observation(reproduced=first_ids == deep_ids, details=details)


async def _deep_offset_client(context: ProbeContext) -> ClientObservation:
    """The client rejects offsets past 9999 before sending."""
    async with _client(context.credentials) as client:
        page = await client.authorities.search(
            query="type:Country", page=3335, page_size=3
        )
    return ClientObservation(count=len(page), note="authorities.search(offset=10002)")


async def _bogus_filter_raw(context: ProbeContext) -> Observation:
    bogus = await context.client.send(
        "lobidgnd.bogus-filter-empty.bogus",
        Req(
            url=SEARCH_URL,
            params={
                "q": "preferredName:Twain",
                "filter": "type:BogusType",
                "size": "5",
            },
        ),
    )
    person = await context.client.send(
        "lobidgnd.bogus-filter-empty.person",
        Req(
            url=SEARCH_URL,
            params={"q": "preferredName:Twain", "filter": "type:Person", "size": "5"},
        ),
    )
    if bogus.response is None or person.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})

    def _total(outcome) -> int | None:
        body = _json(outcome.response)
        total = body.get("totalItems") if isinstance(body, dict) else None
        return total if isinstance(total, int) else None

    bogus_total = _total(bogus)
    person_total = _total(person)
    return Observation(
        # A 200 without a readable totalItems says nothing about the defect.
        reproduced=(
            None
            if bogus_total is None or person_total is None
            else bogus_total == 0 and person_total > 0
        ),
        details={
            "bogus_status": bogus.response.status_code,
            "bogus_total": bogus_total,
            "person_status": person.response.status_code,
            "person_total": person_total,
            "count": bogus_total,
        },
    )


async def _bogus_filter_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.authorities.search(
            query="preferredName:Twain",
            filters=GndFilter(entity_type="BogusType"),
            page_size=5,
        )
    return ClientObservation(
        count=len(page), note="authorities.search(filter=type:BogusType)"
    )


BATTERY = ApiBattery(
    api="lobidgnd",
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
                params={
                    "q": "preferredName:Twain",
                    "filter": "type:BogusType",
                    "size": "5",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=SEARCH_URL, params={"q": "preferredName:Twain", "size": "5"}
                )
            },
            notes="type: is the enum-typed entity filter; a bogus value "
            "answers a normal 200 envelope with totalItems 0.",
            client_call=_p1_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=SEARCH_URL,
                params={
                    "q": "preferredName:Twain",
                    "filtr": "type:Person",
                    "size": "5",
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=SEARCH_URL, params={"q": "preferredName:Twain", "size": "5"}
                ),
                "filtered": Req(
                    url=SEARCH_URL,
                    params={
                        "q": "preferredName:Twain",
                        "filter": "type:Person",
                        "size": "5",
                    },
                ),
            },
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=SEARCH_URL, params={"q": "*", "size": "10000"}),
            requested_size=10000,
            documented_max=DOCUMENTED_SIZE_MAX,
            notes="Live on 2026-12-06 the route served size=10000 in full "
            "(10000 members), so no clamp happens at ten times the "
            "documented maximum; the answer body is large (about 33 MB).",
            client_call=_p3_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=SEARCH_URL, params={"q": "*", "from": "10000", "size": "5"}
            ),
            baselines={
                "first_page": Req(
                    url=SEARCH_URL, params={"q": "*", "from": "0", "size": "5"}
                ),
                "last_in_window_page": Req(
                    url=SEARCH_URL, params={"q": "*", "from": "9995", "size": "5"}
                ),
            },
            window=SEARCH_WINDOW,
            client_call=_p4_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            notes="The client dialect rejects offsets past 9999, but live "
            "on 2026-12-06 the API answered from=10000 with new records, "
            "so the guard is conservative rather than a workaround.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{RECORD_URL}/{MISSING_ID}.json"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            expected_status=500,
            notes=MISSING_ID
            + " confirmed nonexistent live on 2026-12-06: the record route "
            "answers HTTP 500 with a Spring template error body "
            "(lobidgnd-07), stable across every stored run, so the case "
            "records 500 as the expected status and the classifier reports "
            "the documented quirk instead of a nightly inconclusive.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=SEARCH_URL, params={"q": "preferredName:Twain", "size": "1"}
            ),
            notes="Descriptive: quota headers on an ordinary 200.",
        ),
    ],
)


TARGETED = [
    TargetedProbe(
        probe_id="lobidgnd.deep-offset-wrap",
        api="lobidgnd",
        item_ids=["lobidgnd-01"],
        description="At from=10000 the documented wrap claim did not "
        "reproduce live on 2026-12-06: type:Country holds only about 300 "
        "records, so the deep offset lies past the end of the result and "
        "the route correctly answers an empty member list. The probe then "
        "reports reproduced=None with problem deep_offset_past_end, "
        "because an empty page can neither show nor refute a wrap; it "
        "compares pages only when the first page reports a total past "
        "the 10000 window.",
        expected_upstream_defect="A deep page silently repeats the first "
        "page instead of erroring or emptying.",
        raw=_deep_offset_raw,
        client=_deep_offset_client,
        expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
    ),
    TargetedProbe(
        probe_id="lobidgnd.bogus-filter-empty",
        api="lobidgnd",
        item_ids=["lobidgnd-04"],
        description="A bogus filter value answers a normal 200 envelope "
        "with totalItems 0 while the valid type filter answers a nonzero "
        "total.",
        expected_upstream_defect="A typo'd entity type reads as an empty "
        "class instead of an error.",
        raw=_bogus_filter_raw,
        client=_bogus_filter_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
]
